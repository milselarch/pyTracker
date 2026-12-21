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
import json

import TimeDay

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

    def pushTransactions(self, transactions, dayStates=None):
        assert self.database is not None
        return self.database.pushTransactions(
            self.username, transactions, dayStates=dayStates
        )

    def getTransactionsAfter(self, lastTx, count=None):
        return self.database.getTransactionsAfter(
            self.username, lastTx, count
        )

    def pushDayStates(self, dayStates, origin=None):
        assert self.database is not None
        return self.database.pushDayStates(
            self.username, dayStates, origin=origin
        )

    def getDayStatesAfter(self, lastDaySyncID=None, count=None):
        return self.database.getDayStatesAfter(
            self.username, lastDaySyncID, count
        )

    def getLatestDaySyncID(self):
        return self.database.getLatestDaySyncID(self.username)

    def pushDays(self, dayStates, origin=None):
        return self.pushDayStates(dayStates, origin=origin)

    def pullDays(self, lastDaySyncID=None, count=None):
        return self.getDayStatesAfter(lastDaySyncID, count)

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
        self.makeTables()

    def makeTables(self):
        """Create the tables used by the authoritative day sync.

        Older pyTracker servers only persisted the transaction log.  Day
        state is now the source of truth for what a client should see, so we
        persist the latest snapshot of each day (metadata + timeslots) and
        let the most recently modified client win for that day.
        """
        self.executeQuery("""
            CREATE TABLE IF NOT EXISTS day_states (
                username VARCHAR(128) NOT NULL,
                epochDays BIGINT NOT NULL,
                dayDate VARCHAR(32) NOT NULL,
                clientStamp BIGINT NOT NULL,
                syncID BIGINT NOT NULL,
                syncStamp BIGINT NOT NULL,
                origin VARCHAR(128) DEFAULT '' NOT NULL,
                data LONGTEXT NOT NULL,
                UNIQUE (username, epochDays),
                UNIQUE (username, syncID)
            )
        """)
        self.database.commit()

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

    @staticmethod
    def _decodeDayState(rawData):
        if type(rawData) is bytes:
            rawData = rawData.decode('utf-8')
        return json.loads(rawData)

    @staticmethod
    def _encodeDayState(state):
        return json.dumps(state, sort_keys=True, default=str)

    @staticmethod
    def _stateEpochDays(state):
        epochDays = state.get('epochDays', None)
        if epochDays is None:
            date = state.get('date', None)
            if date is None:
                raise ValueError(f'DAY STATE WITHOUT DATE {state}')
            epochDays = TimeDay.Day.toEpochDays(date)
        return int(epochDays)

    @staticmethod
    def _stateChangeStamp(state):
        stamp = state.get('changeStamp', None)
        if stamp is None:
            stamp = state.get('stamp', 0)
        if stamp is None:
            stamp = 0
        return int(stamp)

    def getLatestDaySyncID(self, username):
        self.executeQuery("""
            SELECT MAX(syncID) FROM day_states
            WHERE username = %s
        """, (username,))
        result = self.cursor.fetchone()
        if result is None or result[0] is None:
            return -1
        return int(result[0])

    def getDayState(self, username, epochDays):
        self.executeQuery("""
            SELECT data FROM day_states
            WHERE username = %s AND epochDays = %s
            LIMIT 1
        """, (username, int(epochDays)))
        result = self.cursor.fetchone()
        if result is None:
            return None
        return self._decodeDayState(result[0])

    def pushDayStates(
        self, username, dayStates, origin=None, commit=True
    ):
        """Persist authoritative day snapshots using per-day LWW.

        A snapshot contains both the day metadata and all of that day's
        timeslots.  If a client has a newer change stamp than the version
        currently stored then its snapshot replaces the previous snapshot in
        its entirety.  Otherwise the existing (newer) snapshot is returned
        so the pushing client can update itself to the authoritative state.
        """
        canonical = []
        if dayStates is None:
            dayStates = []

        for rawState in dayStates:
            state = dict(rawState)
            epochDays = self._stateEpochDays(state)
            changeStamp = self._stateChangeStamp(state)
            dayDate = state.get('date', None)
            if dayDate is None:
                dayDate = TimeDay.Day.toDatestring(epochDays)

            self.executeQuery("""
                SELECT clientStamp, syncID, data FROM day_states
                WHERE username = %s AND epochDays = %s
                LIMIT 1
            """, (username, epochDays))
            existing = self.cursor.fetchone()

            if existing is not None:
                existingStamp = int(existing[0])
                if existingStamp > changeStamp:
                    # this client's snapshot is stale; the existing
                    # snapshot is authoritative for this day
                    canonical.append(self._decodeDayState(existing[2]))
                    continue

            newSyncID = max(1, self.getLatestDaySyncID(username) + 1)
            syncStamp = int(time.time() * 1000)

            state['epochDays'] = epochDays
            state['date'] = dayDate
            state['changeStamp'] = changeStamp
            state['syncID'] = newSyncID
            state['syncStamp'] = syncStamp
            state['origin'] = state.get('origin', origin)

            encoded = self._encodeDayState(state)
            state['syncHash'] = hashlib.sha1(
                encoded.encode('utf-8')
            ).hexdigest()
            encoded = self._encodeDayState(state)

            if existing is None:
                self.executeQuery("""
                    INSERT INTO day_states (
                        username, epochDays, dayDate, clientStamp,
                        syncID, syncStamp, origin, data
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    username, epochDays, dayDate, changeStamp,
                    newSyncID, syncStamp, state.get('origin'), encoded
                ))
            else:
                self.executeQuery("""
                    UPDATE day_states SET
                        dayDate = %s, clientStamp = %s, syncID = %s,
                        syncStamp = %s, origin = %s, data = %s
                    WHERE username = %s AND epochDays = %s
                """, (
                    dayDate, changeStamp, newSyncID, syncStamp,
                    state.get('origin'), encoded, username, epochDays
                ))

            canonical.append(state)

        if commit:
            self.database.commit()

        return canonical

    def getDayStatesAfter(
        self, username, lastDaySyncID=None, count=None
    ):
        lastDaySyncID = -1 if lastDaySyncID is None else int(lastDaySyncID)
        count = 1024 if count is None else max(int(count), 1)

        self.executeQuery("""
            SELECT syncID, data FROM day_states
            WHERE username = %s AND syncID > %s
            ORDER BY syncID ASC LIMIT %s
        """, (username, lastDaySyncID, count))

        states = []
        while True:
            row = self.cursor.fetchone()
            if row is None:
                break
            states.append(self._decodeDayState(row[1]))

        latestSyncID = self.getLatestDaySyncID(username)
        if len(states) == 0:
            done = True
        else:
            done = int(states[-1].get('syncID', lastDaySyncID)) >= latestSyncID

        return states, done

    def pushDays(self, username, dayStates, origin=None, commit=True):
        return self.pushDayStates(
            username, dayStates, origin=origin, commit=commit
        )

    def pullDays(
        self, username, lastDaySyncID=None, count=None
    ):
        return self.getDayStatesAfter(
            username, lastDaySyncID, count
        )

    def getDayStates(
        self, username, lastDaySyncID=None, count=None
    ):
        return self.getDayStatesAfter(
            username, lastDaySyncID, count
        )

    def applyTransactionsToDayStates(
        self, username, transactions, commit=True
    ):
        """Fallback for legacy clients that do not push day snapshots.

        This keeps the server's authoritative day state in sync with a raw
        transaction stream.  New clients send full day snapshots, in which
        case this method is not used (a full snapshot always wins over
        merging individual transactions).
        """
        for tx in transactions:
            txdata = tx.txdata
            operation = tx.operation
            changeStamp = tx.stamp
            if changeStamp is None:
                changeStamp = tx.syncStamp
            if changeStamp is None:
                changeStamp = int(time.time() * 1000)
            changeStamp = int(changeStamp)

            if operation == 'DAY_EDIT':
                epochDays = TimeDay.Day.toEpochDays(txdata['date'])
                state = self.getDayState(username, epochDays)
                if state is None:
                    state = {
                        'date': txdata['date'],
                        'epochDays': epochDays,
                        'reasons': '',
                        'valid': TimeDay.Day.DEFAULT_DAY_STATUS,
                        'timeSlots': []
                    }

                state = dict(state)
                state['reasons'] = txdata.get('reasons', '')
                state['valid'] = txdata.get('valid', state.get('valid'))
                state['stamp'] = txdata.get('stamp', state.get('stamp'))
                state['timeSlots'] = list(state.get('timeSlots', []))
            else:
                epochDays = int(txdata['epochDays'])
                state = self.getDayState(username, epochDays)
                if state is None:
                    state = {
                        'date': TimeDay.Day.toDatestring(epochDays),
                        'epochDays': epochDays,
                        'reasons': '',
                        'valid': TimeDay.Day.DEFAULT_DAY_STATUS,
                        'timeSlots': []
                    }

                state = dict(state)
                slots = [
                    dict(slot) for slot in state.get('timeSlots', [])
                ]
                stamp = txdata.get('stamp')
                slotIndex = None
                for index, slot in enumerate(slots):
                    if slot.get('stamp') == stamp:
                        slotIndex = index
                        break

                if operation in ('MAKE_SLOT', 'EDIT_SLOT'):
                    slot = dict(txdata)
                    if slotIndex is None:
                        slots.append(slot)
                    else:
                        slots[slotIndex] = slot
                elif operation == 'DELETE_SLOT':
                    if slotIndex is not None:
                        slots.pop(slotIndex)

                slots.sort(key=lambda slot: (
                    slot.get('ordering', slot.get('stamp', 0)),
                    slot.get('stamp', 0)
                ))
                state['timeSlots'] = slots

            state['changeStamp'] = changeStamp
            state['origin'] = tx.origin
            self.pushDayStates(
                username, [state], origin=tx.origin, commit=False
            )

        if commit:
            self.database.commit()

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

    def pushTransactions(
        self, username, transactions, commit=True, dayStates=None
    ):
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

        if len(txparams) > 0:
            self.executeMany("""
                INSERT INTO transactions (
                    ID, stamp, localhash, hash, username, origin,
                    operation, data, localID
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, txparams)

        if dayStates is not None:
            self.pushDayStates(
                username, dayStates, commit=False
            )
        else:
            # legacy client: derive authoritative day state from its tx
            # stream when it did not explicitly include day snapshots
            self.applyTransactionsToDayStates(
                username, transactions, commit=False
            )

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
