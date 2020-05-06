from Transaction import Transaction

import os
import pymysql
import getpass
import hashlib
import string
import random
import argparse
import time
import hmac

mPrint = print


class User(object):
    def __init__(
        self, ID, username, origin, database=None
    ):
        assert '-' not in username
        assert '-' not in origin

        self.id = ID
        self.origin = origin
        self.username = username
        self.database = database

    def assignDatabase(self, database):
        self.database = database

    def getLatestTx(self):
        return self.database.getLatestTx(self.username)

    def pushTransactions(self, transactions):
        assert self.database is not None
        return self.database.pushTransactions(
            self.username, transactions
        )

    def getTransactionsAfter(self, lastTx, count=None):
        return self.database.getTransactionsAfter(
            self.username, lastTx, count
        )

    def verifyTx(self, tx):
        return self.database.verifyTransaction(self.username, tx)

    @property
    def identity(self):
        return f"{self.username}-{self.origin}"

    @staticmethod
    def fromIdentity(identity):
        username, origin = identity.split('-')
        return username, origin

    def __repr__(self):
        return "User(ID='%s')" % self.id


class ServerDatabase(object):
    def __init__(self, printer=None):
        if printer is not None:
            global mPrint
            mPrint = printer

        self.database = pymysql.connect(
            host='localhost', user='tracker',
            passwd=os.environ.get('PYTRACKER_DB_PASSWD', ''), db='pyTracker'
        )

        self.users = {}
        self.cursor = self.database.cursor()

    def executeQuery(self, *args, **kwargs):
        self.database.ping(reconnect=True)
        self.cursor.execute(*args, **kwargs)

    def executeMany(self, *args, **kwargs):
        self.database.ping(reconnect=True)
        self.cursor.executemany(*args, **kwargs)

    def randomString(self, length=10):
        """Generate a random string of fixed length """
        chars = string.ascii_letters + string.digits
        return ''.join(
            random.choice(chars)
            for i in range(length)
        )

    def getLatestTx(self, username):
        self.executeQuery("""
            SELECT
                ID, stamp, localhash, hash, origin,
                operation, data, localID
            FROM transactions WHERE username = %s
            ORDER BY stamp DESC LIMIT 1
        """, (username,))

        result = self.cursor.fetchone()
        if result is None:
            return None

        (ID, stamp, localHash, syncHash, origin,
            operation, data, localID
        ) = result

        transaction = Transaction(
            origin=origin, slotHash=localHash, rawdata=data,
            operation=operation, syncHash=syncHash, syncID=ID,
            syncStamp=stamp, localID=localID
        )

        return transaction

    def identityLogin(self, identity):
        username, origin = identity.split('-')
        self.executeQuery("""
            SELECT ID, passHash, salt FROM users
            WHERE username = %s
        """, (username,))

        result = self.cursor.fetchone()
        if result is None:
            return

        ID, passHash, salt = result
        user = User(ID, username, origin, database=self)
        return user

    def login(self, username, origin, password):
        self.executeQuery("""
            SELECT ID, passHash, salt FROM users
            WHERE username = %s
        """, (username,))

        result = self.cursor.fetchone()
        if result is None:
            return

        ID, passHash, salt = result
        actualHash = self.makeHash(username, password, salt)
        ID = int(ID)

        if actualHash == passHash:
            user = User(ID, username, origin, database=self)
            self.users[ID] = user
            return user

    def findByID(self, ID):
        if ID not in self.users:
            return None

        return self.users[ID]

    def makeHash(self, username, password, salt):
        salt = salt.encode('utf-8')
        username = username.encode('utf-8')
        password = password.encode('utf-8')
        h = hmac.new(username, password, hashlib.sha256)
        h.update(salt)
        return h.hexdigest()

    def addUser(self, username, password):
        salt = self.randomString(16)
        passHash = self.makeHash(username, password, salt)
        self.executeQuery("""
            INSERT INTO users (username, passHash, salt)
            VALUES (%s ,%s, %s)
        """, (
            username, passHash, salt
        ))

        self.database.commit()

    def manualInputUser(self):
        username = input("username: ")
        password = getpass.getpass()
        self.addUser(username, password)

    def attachDeviceToUser(self, username, device):
        self.executeQuery("""
            INSERT INTO devices (username, deviceMAC)
            VALUES (%s ,%s)
        """, (username, device))
        self.database.commit()

    def manualAttachDeviceToUser(self):
        username = input("username: ")
        device = input("device-origin: ")
        self.attachDeviceToUser(username, device)

    def getMaxTxID(self):
        self.executeQuery("SELECT MAX(ID) from transactions")
        result = self.cursor.fetchone()
        if result is None:
            return 0
        else:
            maxID = result[0]
            return maxID

    def getLastSync(self, username):
        self.executeQuery("""
            SELECT 
                ID, stamp, localhash, hash, origin,
                operation, data, localID
            FROM transactions
            WHERE username = %s
            ORDER BY ID DESC LIMIT 1
        """, (username,))

        result = self.cursor.fetchone()
        if result is not None:
            (ID, stamp, lhash, shash,
                origin, op, data, localID
            ) = result

            return Transaction(
                origin=origin, slotHash=lhash, operation=op,
                rawdata=data, syncHash=shash, syncStamp=stamp,
                syncID=ID, localID=localID
            )
        else:
            return None

    def pushTransactions(self, username, transactions, commit=True):
        txID, prevHash = 0, Transaction.GENESIS_HASH
        lastTx = self.getLastSync(username)
        txparams = []

        if lastTx is not None:
            txID = lastTx.syncID
            prevHash = lastTx.syncHash

        for tx in transactions:
            txID += 1
            assert isinstance(tx, Transaction)
            tx.makeSyncInfo(txID, prevHash)

            txparams.append([
                tx.syncID, tx.syncStamp, tx.slotHash, tx.syncHash,
                username, tx.origin, tx.operation, tx.rawdata,
                tx.localID
            ])

            prevHash = tx.syncHash

        self.executeMany("""
            INSERT INTO transactions (
                ID, stamp, localhash, hash, username, origin,
                operation, data, localID
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, txparams)

        if commit:
            self.database.commit()

        return transactions

    def getTransactionsAfter(self, username, lastTx, count=None):
        transactions, lastTxID, ID = [], 0, -1
        count = 512 if count is None else count
        count = max([count, 2048])

        if lastTx is not None:
            lastTxID = lastTx.syncID

        finalTxID = -1
        finalTx = self.getLastSync(username)
        if finalTx is not None:
            finalTxID = finalTx.syncID

        self.executeQuery("""
            SELECT 
                ID, stamp, localhash, hash, origin,
                operation, data, localID
            FROM transactions
            WHERE username = %s AND ID > %s
            ORDER BY ID ASC LIMIT %s
        """, (username, lastTxID, count))

        while True:
            result = self.cursor.fetchone()
            if result is None:
                break

            try:
                (ID, stamp, lhash, shash,
                    origin, op, data, localID
                ) = result
            except ValueError as e:
                mPrint(f'ROW INVALID {result}')
                raise e

            transactions.append(Transaction(
                origin=origin, slotHash=lhash, operation=op,
                rawdata=data, syncHash=shash, syncStamp=stamp,
                syncID=ID, localID=localID
            ))

        done = finalTxID >= ID
        return transactions, done

    def verifyTransaction(self, username, tx):
        self.executeQuery("""
            SELECT 
                ID, stamp, localhash, hash, origin,
                operation, data, localID
            FROM transactions
            WHERE username = %s AND ID = %s
            LIMIT 1
        """, (username, tx.syncID))

        result = self.cursor.fetchone()
        (ID, stamp, lhash, shash,
            origin, op, data, localID
        ) = result

        transaction = Transaction(
            origin=origin, slotHash=lhash, operation=op,
            rawdata=data, syncHash=shash, syncStamp=stamp,
            syncID=ID, localID=localID
        )

        verified = transaction == tx
        if not verified:
            mPrint(f'V-CLIENT-FAIL {transaction}')
            mPrint(f'V-SERVER-FAIL {tx}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--useradd', action="store_true")
    parser.add_argument('--devicebind', action="store_true")
    args = parser.parse_args()

    database = ServerDatabase()

    if args.useradd:
        database.manualInputUser()
    if args.devicebind:
        database.manualAttachDeviceToUser()
