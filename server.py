from flask import Flask
from flask import Flask, jsonify, request
from flask_jwt_extended import (
    JWTManager, jwt_required, create_access_token,
    jwt_refresh_token_required, create_refresh_token,
    get_jwt_identity, fresh_jwt_required
)

from werkzeug.security import safe_str_cmp

from Transaction import Transaction
from ServerDatabase import ServerDatabase
from ServerDatabase import User

import argparse

import config
import CmdTypes
import logging
import re

QTYPES = CmdTypes.CmdTypes

# https://flask-jwt-extended.readthedocs.io/en/stable/token_freshness/
conf = config.config()

app = Flask(__name__)
mPrint = app.logger.info

app.debug = True
app.config['SECRET_KEY'] = conf["secret"]
gunicorn_logger = logging.getLogger('gunicorn.log')
app.logger.handlers.extend(gunicorn_logger.handlers)
app.logger.setLevel(logging.INFO)
app.logger.debug('this will show in the log')
jwt = JWTManager(app)

database = ServerDatabase()

# Standard login endpoint. Will return a fresh access token and
# a refresh token


@app.route('/test', methods=['POST'])
def test():
    app.logger.debug("this is a DEBUG message")
    app.logger.info("this is an INFO message")
    app.logger.warning("this is a WARNING message")
    app.logger.error("this is an ERROR message")
    app.logger.critical("this is a CRITICAL message")
    return jsonify("hello world")


@app.route('/login', methods=['POST'])
def login():
    response = {'error': False, 'msg': None}

    if request.json is None:
        response['error'] = True
        response['msg'] = "No JSON params"
        return jsonify(response), 401

    device = request.json.get('device', None)
    username = request.json.get('username', None)
    password = request.json.get('password', None)

    user = database.login(username, device, password)
    if user is None:
        response['error'] = True
        response['msg'] = "Bad username or device or password"
        return jsonify(response), 401

    # create_access_token supports an optional 'fresh' argument,
    # which marks the token as fresh or non-fresh accordingly.
    # As we just verified their username and password, we are
    # going to mark the token as fresh here.

    refresh_token = create_refresh_token(identity=user.identity)
    access_token = create_access_token(
        identity=user.identity, fresh=True
    )

    response['access_token'] = access_token
    response['refresh_token'] = refresh_token
    return jsonify(response), 200


# Refresh token endpoint. This will generate a new access token from
# the refresh token, but will mark that access token as non-fresh,
# as we do not actually verify a password in this endpoint.
@app.route('/refresh', methods=['POST'])
@jwt_refresh_token_required
def refresh():
    current_user = get_jwt_identity()
    new_token = create_access_token(identity=current_user, fresh=False)
    ret = {'access_token': new_token}
    return jsonify(ret), 200


# Fresh login endpoint. This is designed to be used if we need to
# make a fresh token for a user (by verifying they have the
# correct username and password). Unlike the standard login endpoint,
# this will only return a new access token, so that we don't keep
# generating new refresh tokens, which entirely defeats their point.
@app.route('/fresh-login', methods=['POST'])
def fresh_login():
    device = request.json.get('device', None)
    username = request.json.get('username', None)
    password = request.json.get('password', None)
    user = database.login(username, device, password)

    if user is None:
        mPrint(f'LOGIN-REJECT {username} {device}')
        msg = "Bad username or device or or password"
        return jsonify({"msg": msg}), 401

    mPrint(f'LOGIN-REJECT {username} {device}')
    new_token = create_access_token(identity=user.identity, fresh=True)
    ret = {'access_token': new_token}
    return jsonify(ret), 200


# Any valid JWT can access this endpoint
@app.route('/protected', methods=['GET'])
@jwt_required
def protected():
    identity = get_jwt_identity()
    return jsonify(logged_in_as=identity), 200


# Only fresh JWTs can access this endpoint
@app.route('/protected-fresh', methods=['GET'])
@fresh_jwt_required
def protected_fresh():
    identity = get_jwt_identity()
    return jsonify(fresh_logged_in_as=identity), 200


@app.route('/ping', methods=['POST'])
@jwt_required
def ping():
    ret = {'success': True, 'valid': True}
    return jsonify(ret), 200


@app.route('/last-update', methods=['POST'])
@jwt_required
def last_update():
    identity = get_jwt_identity()
    user = database.identityLogin(identity)
    lastTx = user.getLatestTx()
    rawLastTx = None

    if lastTx is not None:
        rawLastTx = lastTx.toExtraDict()

    lastDaySyncID = user.getLatestDaySyncID()

    return jsonify({
        'success': True, 'valid': True,
        'lastTx': rawLastTx,
        'lastDaySyncID': lastDaySyncID,
        'last_day_sync_id': lastDaySyncID
    }), 200


@app.route('/push-transactions', methods=['POST'])
@jwt_required
def push_transactions():
    identity = get_jwt_identity()
    user = database.identityLogin(identity)
    clientLastTx = request.json.get('last_tx', None)
    lastTx = user.getLatestTx()

    rawTransactions = request.json.get('transactions', [])
    dayStates = request.json.get('days', None)
    if dayStates is None:
        dayStates = request.json.get('day_states', None)
    if isinstance(dayStates, dict):
        dayStates = [dayStates]

    # A client that sends authoritative day snapshots does not need to be
    # perfectly caught up on the transaction log: the snapshots themselves
    # determine the server's state for each day.  Keep the old strict check
    # for legacy clients that only send raw transactions.
    snapshotMode = dayStates is not None
    response = {'error': False, 'caughtup': False}
    transactions = []

    if clientLastTx is not None:
        clientLastTx = Transaction(**clientLastTx)

    if (not snapshotMode) and (clientLastTx != lastTx):
        mPrint(f'CL_LAST_TX {clientLastTx}')
        mPrint(f'SE_LAST_TX {lastTx}')
        response['error'] = QTYPES.TX_PUSH_MISMATCH
        response['caughtup'] = False
        return jsonify(response), 200

    for rawTx in rawTransactions:
        if rawTx is None:
            mPrint(f'CL_LAST_TX {clientLastTx}')
            mPrint(f'SE_LAST_TX {lastTx}')
            mPrint(f'NONE RAWTXS {rawTransactions}')
            response['error'] = QTYPES.TX_RAW_NULL
            return jsonify(response), 200

        transaction = Transaction(**rawTx)
        transactions.append(transaction)

    canonicalDays = []
    if snapshotMode:
        canonicalDays = user.pushDayStates(
            dayStates, origin=user.origin
        )
        # Transactions are still appended to the audit log, but they must
        # not be replayed over the full day snapshots we just stored.
        syncs = user.pushTransactions(transactions, dayStates=[])
    else:
        syncs = user.pushTransactions(transactions)

    response['transactions'] = [
        transaction.toExtraDict() for transaction in syncs
    ]
    response['days'] = canonicalDays
    response['day_states'] = canonicalDays
    response['last_day_sync_id'] = user.getLatestDaySyncID()

    response['caughtup'] = True
    return jsonify(response), 200


@app.route('/pull-transactions', methods=['POST'])
@jwt_required
def pull_transactions():
    identity = get_jwt_identity()
    user = database.identityLogin(identity)
    response = {'error': False}

    count = request.json.get('count', None)
    clientLastTx = request.json.get('last_tx', None)
    lastDaySyncID = request.json.get('last_day_sync_id', None)
    if lastDaySyncID is None:
        lastDaySyncID = request.json.get('last_day_tx', None)
    # mPrint(f'PULL CL_LAST_TX {clientLastTx} {count}')

    if clientLastTx is not None:
        clientLastTx = Transaction(**clientLastTx)
        verified = user.verifyTx(clientLastTx)

        if verified:
            response['error'] = QTYPES.TX_PULL_MISMATCH
            return jsonify(response), 200

    unsynced, done = user.getTransactionsAfter(
        clientLastTx, count
    )

    dayStates, daysDone = user.getDayStatesAfter(
        lastDaySyncID, count
    )

    response['done'] = done and daysDone
    response['transactions'] = [tx.toExtraDict() for tx in unsynced]
    response['days'] = dayStates
    response['day_states'] = dayStates
    response['last_day_sync_id'] = user.getLatestDaySyncID()
    return jsonify(response), 200


@app.route('/push-days', methods=['POST'])
@app.route('/push-day-states', methods=['POST'])
@app.route('/push-day', methods=['POST'])
@jwt_required
def push_days():
    identity = get_jwt_identity()
    user = database.identityLogin(identity)

    dayStates = request.json.get('days', None)
    if dayStates is None:
        dayStates = request.json.get('day_states', None)
    if dayStates is None:
        dayStates = request.json.get('day', [])
    if isinstance(dayStates, dict):
        dayStates = [dayStates]

    canonicalDays = user.pushDayStates(
        dayStates, origin=user.origin
    )
    return jsonify({
        'success': True,
        'error': False,
        'days': canonicalDays,
        'day_states': canonicalDays,
        'last_day_sync_id': user.getLatestDaySyncID()
    }), 200


@app.route('/pull-days', methods=['POST'])
@app.route('/pull-day-states', methods=['POST'])
@app.route('/pull-day', methods=['POST'])
@jwt_required
def pull_days():
    identity = get_jwt_identity()
    user = database.identityLogin(identity)

    lastDaySyncID = request.json.get('last_day_sync_id', None)
    if lastDaySyncID is None:
        lastDaySyncID = request.json.get('last_day_tx', None)
    count = request.json.get('count', None)

    dayStates, done = user.getDayStatesAfter(
        lastDaySyncID, count
    )
    return jsonify({
        'success': True,
        'error': False,
        'days': dayStates,
        'day_states': dayStates,
        'done': done,
        'last_day_sync_id': user.getLatestDaySyncID()
    }), 200


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--print', action='store_true'
    )

    args = parser.parse_args()
    if args.print:
        mPrint = print

    app.run()
