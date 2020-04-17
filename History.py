from Transaction import Transaction
from Accumulator import Accumulator
from collections import deque

import cProfile
import datetime
import sqlite3
import time
import json

import ServerDatabase
import CmdTypes
import TxtHistory
import TimeSlot
import TimeDay
import mTypes
import requests
import traceback
import config
import sys

QTYPES = CmdTypes.CmdTypes
Datetime = datetime.datetime

conf = config.config()
TimeSlot = TimeSlot.TimeSlot
Day = TimeDay.Day


class History(TxtHistory.History):
    BATCH_SIZE = 256
    LAST_STAMP = None

    def __init__(self, fake_time=False, assume_id=True):
        assert type(fake_time) is bool
        self.databaseFile = None
        self.fakeStart = None
        self.fakeCount = 0
        self.loadingFile = False
        self.fakeTime = fake_time
        self.assumeID = assume_id
        self.slotLastID = None
        self.dayLastID = None

        self.database = None
        self.cursor = None

        self.lastTokenRefresh = None
        self.allowCommits = True

        self.server = None
        self.username = None
        self.access_token = None
        self.refresh_token = None
        self.serverHasTx = None
        self.passlength = 8

        self.debug = True

    def getDevice(self):
        return conf["ID"]

    def getServer(self):
        return self.patchAddress(self.server)

    def isAuthenticated(self):
        return self.access_token is not None

    def isDatabaseLoaded(self):
        return (
            self.lastFilename.endswith('.db') and
            self.cursor is not None
        )

    def patchAddress(self, address):
        if address.startswith('http://'):
            assert address.startswith((
                'http://localhost:',
                'http://127.0.0.1:'
            ))

        elif address.startswith(('localhost:', '127.0.0.1:')):
            address = f"http://{address}"
        elif not address.startswith('https://'):
            address = f"https://{address}"

        # print("SERVER", address)
        return address

    def coverAccount(self):
        assert self.username is not None
        assert self.server is not None

        self.cursor.execute("""
            UPDATE timeslots
            SET username = ?, server = ?
            WHERE username IS NULL
        """, (self.username, self.server))

        self.cursor.execute("""
            UPDATE transactions
            SET username = ?, server = ?
            WHERE username IS NULL
        """, (self.username, self.server))

    def remoteLogin(self, server, username, password):
        print('POTATO-LOGIN-REMOTE')
        server = self.patchAddress(server)
        assert server == self.patchAddress(server)

        self.server = server
        self.username = username
        self.password = password
        self.serverHasTx = None

        result = requests.post(f"{server}/login", json={
            'username': username, 'password': password,
            'device': conf["ID"]
        })

        print("RES TEXT", result.text)
        jsonResult = result.json()
        if jsonResult['error'] is False:
            self.access_token = jsonResult['access_token']
            self.refresh_token = jsonResult['refresh_token']
            priority = self.stampMake()

            self.cursor.execute("""
                INSERT OR REPLACE INTO users (
                    priority, username
                ) VALUES (
                    (SELECT 1 + IFNULL(MAX(priority), 0) FROM users),
                    ?
                )
            """, (username,))

            self.cursor.execute("""
                REPLACE INTO servers (
                    username, server, priority,
                    accessToken, refreshToken, passlength
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                username, server, priority, self.access_token,
                self.refresh_token, len(password)
            ))

            self.coverAccount()

        return result

    def logoutLocal(self):
        self.access_token = None
        self.refresh_token = None

    def logoutFully(self):
        print("LOGOUT FULLY")
        self.logoutLocal()
        self.cursor.execute("""
            UPDATE users SET accessToken = '', refreshToken = ''
        """)

    @classmethod
    def stampNow(cls, delay=False, virtual=True):
        if delay:
            time.sleep(0.001)

        timenow = int(time.time() * 1000)

        if cls.LAST_STAMP is None:
            cls.LAST_STAMP = timenow
        elif virtual and timenow <= cls.LAST_STAMP:
            cls.LAST_STAMP += 1
            timenow = cls.LAST_STAMP

        cls.LAST_STAMP = timenow
        return timenow

    def stampMake(self):
        return self.stampNow()

    def _stampMake(self):
        if self.fakeStart is None:
            timenow = int(time.time() * 1000)
            self.fakeStart = timenow

        if self.fakeTime:
            self.fakeCount += 1
            return self.fakeStart + self.fakeCount
        else:
            time.sleep(0.001)
            timenow = int(time.time() * 1000)
            return timenow

    def ban(self):
        self.allowCommits = False

    def unban(self):
        self.allowCommits = True

    def commit(self, commit=True):
        if not commit:
            return False

        assert self.allowCommits
        self.database.commit()
        return True

    def makeTables(self):
        self.cursor.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            username VARCHAR(128) PRIMARY KEY DEFAULT NULL,
            priority INTEGER UNIQUE DEFAULT 1 NOT NULL
            );
            
        CREATE TABLE IF NOT EXISTS servers(
            server VARCHAR(512) PRIMARY KEY NOT NULL,
            username VARCHAR(128) NOT NULL,
            priority INTEGER UNIQUE DEFAULT 1 NOT NULL,
            passhash VARCHAR(512) DEFAULT "" NOT NULL,
            passlength INTEGER DEFAULT 8 NOT NULL,
            salt VARCHAR(128) DEFAULT "" NOT NULL,
            accessToken VARCHAR (2048) DEFAULT "" NOT NULL,
            refreshToken VARCHAR (2048) DEFAULT "" NOT NULL,
            FOREIGN KEY (username) REFERENCES users(username)
            );
            
        CREATE TABLE IF NOT EXISTS syncs(
            localID INTEGER,
            username VARCHAR(128) NOT NULL,
            server VARCHAR (512) NOT NULL,
            
            origin VARCHAR(512) NOT NULL,
            localHash VARCHAR(512) NOT NULL,
            operation VARCHAR(128) NOT NULL,
            rawdata TEXT NOT NULL,
            syncHash VARCHAR(512) NOT NULL,
            syncStamp INTEGER NOT NULL,
            syncID INTEGER NOT NULL,
            
            FOREIGN KEY (username) REFERENCES users(username),
            FOREIGN KEY (server) REFERENCES servers(server),
            PRIMARY KEY (username, server, syncID, syncHash),
            UNIQUE (username, server, localID, origin, operation)
            );
            
        CREATE TABLE IF NOT EXISTS timeslots(
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            epochDays INTEGER NOT NULL,
            stamp INTEGER UNIQUE NOT NULL,
            updateStamp INTEGER UNIQUE NOT NULL,
            origin VARCHAR(512) NOT NULL,
            ordering INTEGER UNIQUE NOT NULL,
            title VARCHAR(512) NOT NULL,
            duration INTEGER NOT NULL,
            surplus INTEGER NOT NULL,
            slotHash VARCHAR(512) DEFAULT "" NOT NULL,
            
            username VARCHAR(128) DEFAULT NULL,
            server VARCHAR (512) DEFAULT NULL,
            
            syncID INTEGER UNIQUE DEFAULT NULL,
            syncHash VARCHAR(512) DEFAULT NULL,
            syncStamp INTEGER DEFAULT NULL,
            
            saved BOOLEAN DEFAULT FALSE NOT NULL,
            deleted BOOLEAN DEFAULT FALSE NOT NULL,
            
            UNIQUE (syncID, syncHash, username, server)
            CHECK(saved IN ('TRUE', 'FALSE')),
            CHECK(deleted IN ('TRUE', 'FALSE')),
            UNIQUE (syncID, server)
            );

        CREATE TABLE IF NOT EXISTS days(
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            epochDays INTEGER NOT NULL,
            stamp INTEGER UNIQUE NOT NULL,
            updateStamp INTEGER UNIQUE NOT NULL,
            origin VARCHAR(512) NOT NULL,
            status VARCHAR(64) NOT NULL,
            comment VARCHAR(2048) DEFAULT "" NOT NULL,
            dayHash	VARCHAR(512) DEFAULT "" NOT NULL,
            
            username VARCHAR(128) DEFAULT NULL,
            server VARCHAR (512) DEFAULT NULL,
            syncHash VARCHAR(512) DEFAULT NULL,
            syncID INTEGER DEFAULT NULL,
            syncStamp INTEGER DEFAULT NULL,
            
            UNIQUE (epochDays, username, server),
            UNIQUE (syncID, syncHash, username, server)
            UNIQUE (epochDays, stamp, username, server),
            UNIQUE (syncID, server)
            );

        CREATE TABLE IF NOT EXISTS transactions(
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            stamp INTEGER UNIQUE NOT NULL,
            cstamp INTEGER NOT NULL,
            syncStamp INTEGER DEFAULT NULL,
            localID INTEGER NOT NULL,
            origin VARCHAR (512) NOT NULL,
            slotHash VARCHAR(512) DEFAULT "" NOT NULL,
            operation VARCHAR(128) NOT NULL,
            data JSON NOT NULL,
            
            username VARCHAR(128) DEFAULT NULL,
            server VARCHAR (512) DEFAULT NULL,
            syncHash VARCHAR(512) DEFAULT NULL,
            syncID INTEGER DEFAULT NULL,
            
            txItem VARCHAR (512) NOT NULL,
            
            UNIQUE (username, server, syncID, syncHash)
            FOREIGN KEY (localID) REFERENCES timeslots(ID),
            FOREIGN KEY (server) REFERENCES servers(server),
            FOREIGN KEY (username) REFERENCES users(username),
            UNIQUE (username, server, syncStamp),
            UNIQUE (username, server, syncHash),
            UNIQUE (syncID, server)
            );
        """)

    def _collectSlots(self):
        slots = []

        while True:
            row = self.cursor.fetchone()
            if row is None:
                break

            (ID, epochDays, stamp, title, duration,
             surplus, ordering, deleted, syncID, slotHash
             ) = row

            assert syncID is None
            assert deleted in ('TRUE', 'FALSE')
            deleted = {'TRUE': True, 'FALSE': False}[deleted]

            slot = TimeSlot(
                parentDay=None, name=title, duration=duration,
                surplus=surplus, ID=ID, ordering=ordering,
                tieToParent=False, stamp=stamp, deleted=deleted,
                syncID=syncID, epochDays=epochDays, slotHash=slotHash
            )

            slots.append(slot)

        return slots

    def _selectUnmadeSlots(self):
        # select slots without transactions
        self.cursor.execute("""
        SELECT 
            ID AS localID,
            epochDays AS epochDays,
            stamp AS stamp,
            title AS title,
            duration AS duration,
            surplus AS surplus,
            ordering AS ordering,
            deleted AS deleted,
            syncID AS syncID,
            slotHash AS slotHash
        FROM timeslots
        WHERE localID NOT IN (
            SELECT localID FROM transactions
        )
        """)

        return self._collectSlots()

    def _selectUnupdatedSlots(self):
        # select slots that don't match transactions
        self.cursor.execute("""
        SELECT 
            timeslots.ID AS localID,
            timeslots.epochDays AS epochDays,
            timeslots.stamp AS stamp,
            timeslots.title AS title,
            timeslots.duration AS duration,
            timeslots.surplus AS surplus,
            timeslots.ordering AS ordering,
            timeslots.deleted AS deleted,
            timeslots.syncID AS syncID,
            NULL
        FROM (
            transactions JOIN timeslots
            ON transactions.localID = timeslots.ID
            AND transactions.slotHash != timeslots.slotHash
            AND transactions.stamp = timeslots.updateStamp
        ) AS t
        INNER JOIN (
            SELECT localID, MAX(stamp) AS maxstamp
            FROM transactions
            GROUP BY localID
        ) AS t2 ON (
           t.localID = t2.localID AND
           t.stamp = t2.maxstamp
        )
        """)

        return self._collectSlots()

    def coverDays(self, commit=True):
        assert self.database is not None
        assert self.cursor is not None
        cursor = self.database.cursor()

        cursor.execute("""
            SELECT 
                ID, epochDays, status, comment,
                syncID, syncHash, syncStamp, stamp
            FROM days WHERE NOT (
                status = 'F' AND comment = ''
            ) AND dayHash = '' AND (
                (username = ? AND server = ?) OR
                (username IS NULL AND server IS NULL)
            )
        """, (self.username, self.server))

        while True:
            row = cursor.fetchone()
            if row is None:
                break

            (ID, epochDays, status, comment,
                syncID, syncHash, syncStamp, stamp
            ) = row

            if status == '1' or status == '0':
                status = bool(int(status))

            day = TimeDay.Day(
                asEpochDays=True, fake=False, ID=ID,
                date=epochDays, reasons=comment, valid=status,
                syncID=syncID, syncHash=syncHash, syncStamp=syncStamp,
                stamp=stamp
            )

            self.dayEdit(
                day, commit=False, desync=True
            )

        self.commit(commit)

    def coverTransactions(self):
        # create txs for slots without txs
        self.coverDays()

        slotsUnmade = self._selectUnmadeSlots()
        for timeslot in slotsUnmade:
            self._slotTransact(
                timeslot, operation=QTYPES.MAKE_SLOT,
                updateStamp=timeslot.stamp, commit=False,
                slotUpdate=True
            )

        self.commit()

        slotsUnupdated = self._selectUnupdatedSlots()
        for timeslot in slotsUnupdated:
            self.slotEdit(timeslot, commit=False)

        self.commit()

    def openDatabase(self, databaseFile=None, makeTables=False):
        self.loadType = 'database'

        if databaseFile is None:
            if self.databaseFile is None:
                databaseFile = 'slot history.txt'
            else:
                databaseFile = self.databaseFile

        else:
            self.databaseFile = databaseFile

        self.lastFilename = databaseFile
        print("DB file", databaseFile)
        self.database = sqlite3.connect(databaseFile)
        self.cursor = self.database.cursor()

        if makeTables:
            self.makeTables()

    def serverTokenRefresh(self):
        assert self.username is not None
        assert self.server is not None
        assert self.refresh_token is not None

        server = self.getServer()
        result = requests.post(
            f"{server}/refresh", headers={
                'Authorization': f"Bearer {self.refresh_token}"
            }
        )

        print("REQ-HEAD", result.request.headers)
        print("REQ-BODY", result.request.body)

        message = None
        json_result = result.json()
        if 'msg' in json_result:
            message = json_result['msg']
        if message == "Signature verification failed":
            self.forgetCredentials()
            return json_result, False

        print("RES-REF", result.text)
        self.access_token = json_result['access_token']
        self.cursor.execute("""
            UPDATE servers
            SET accessToken = ?
            WHERE username = ?
            AND server = ?
        """, (
            self.access_token, self.username, self.server
        ))

        self.commit()
        self.lastTokenRefresh = time.clock()
        return json_result, True

    def cleanLocalTxs(self):
        self.cursor.execute("""
            DELETE FROM transactions WHERE (
                (username = ? AND server = ?) OR
                (username IS NULL AND server IS NULL)
            ) AND origin = ? AND
            syncID IS NULL AND syncHash IS NULL AND
            syncStamp is NULL
        """, (
            self.username, self.server, self.getDevice()
        ))

        self.cursor.execute("""
            UPDATE days SET dayHash = '' WHERE (
                (username = ? AND server = ?) OR
                (username IS NULL AND server IS NULL)
            ) AND origin = ? AND
            syncID IS NULL AND syncHash IS NULL AND
            syncStamp is NULL
        """, (
            self.username, self.server, self.getDevice()
        ))

        self.commit()
        self.coverTransactions()
        self.commit()
        # input('CLEAN TEST END')

    def serverUpdate(self):
        self.cleanLocalTxs()
        lastServerTx = None
        rerenderNeeded = False

        if self.debug:
            # print('DEBUG MODE ON')
            pullRemoteTxs = self.pullRemoteProfile
            pushLocalTxs = self.pushLocalProfile
        else:
            # print('DEBUG MODE OFF')
            pullRemoteTxs = self.pullRemoteTransactions
            pushLocalTxs = self.pushLocalTransactions

        if self.serverHasTx is None:
            response = self.getLatestServerTx()
            # print('LATEST-TX-RESP', response)
            lastServerTx = response['lastTx']
            self.serverHasTx = True

        if lastServerTx is None:
            # server has no transactions
            self.serverHasTx = False
            return pushLocalTxs()

        assert self.serverHasTx
        assert lastServerTx is not None

        self.serverHasTx = True
        lastServerTx = Transaction(**lastServerTx)
        lastSyncedTx = self.getLastSyncedTx()
        print(f'SERV-LAST {lastServerTx}')
        print(f'SYNC-LAST {lastSyncedTx}')

        if lastSyncedTx is None:
            rerenderNeeded |= pullRemoteTxs()
        elif lastServerTx.syncID > lastSyncedTx.syncID:
            # local database lags server syncs
            # pull server transactions before pushing
            rerenderNeeded |= pullRemoteTxs()

        if not (lastSyncedTx is None) and not (lastServerTx is None):
            assert lastServerTx.syncID >= lastSyncedTx.syncID

        rerenderNeeded |= pushLocalTxs()
        return rerenderNeeded

    def pushLocalProfile(self, *args, **kwargs):
        pusher = self.pushLocalTransactions
        profiler = cProfile.Profile()
        result = profiler.runcall(pusher, *args, **kwargs)
        stamp = int(Datetime.now().timestamp())
        profiler.dump_stats(f'profiles/pusher-{stamp}.record')
        return result

    def pullRemoteProfile(self, *args, **kwargs):
        puller = self.pullRemoteTransactions
        profiler = cProfile.Profile()
        result = profiler.runcall(puller, *args, **kwargs)
        stamp = int(Datetime.now().timestamp())
        profiler.dump_stats(f'profiles/puller-{stamp}.record')
        return result

    def getLastSyncedTx(self):
        self.cursor.execute("""
            SELECT 
                ID, localID, origin, slotHash,
                operation, data, syncID, syncHash,
                syncStamp, cstamp
            FROM transactions WHERE 
                syncHash IS NOT NULL AND
                username = ? AND server = ?
            ORDER BY stamp DESC LIMIT 1
        """, (self.username, self.server))

        row = self.cursor.fetchone()
        if row is None:
            return None

        (ID, localID, origin, slotHash, operation,
            rawdata, syncID, syncHash, syncStamp,
            stamp, cstamp
        ) = row

        assert type(rawdata) is str
        transaction = Transaction(
            origin=origin, slotHash=slotHash, operation=operation,
            localID=localID, rawdata=rawdata, syncID=syncID,
            syncHash=syncHash, syncStamp=syncStamp, ID=ID,
            cstamp=cstamp
        )

        return transaction

    def getRawLastSyncedTx(self, synctx=None):
        if synctx is None:
            synctx = self.getLastSyncedTx()

        if synctx is not None:
            return synctx.toExtraDict()
        else:
            return None

    def getUnsyncedLocalTxs(self):
        self.cursor.execute("""
            SELECT
                ID, localID, origin, slotHash,
                operation, data, cstamp
            FROM transactions WHERE (
                syncHash IS NULL AND (
                    (username = ? AND server = ?) OR
                    (username IS NULL AND server IS NULL)
                )
            ) ORDER BY ID
        """, (self.username, self.server))

        transactions = []

        while True:
            row = self.cursor.fetchone()
            if row is None:
                break

            (ID, localID, origin, slotHash,
                operation, rawdata, cstamp
            ) = row

            # input(f'TXDATA {rawdata} {type(rawdata)}')
            try:
                transactions.append(Transaction(
                    origin=origin, slotHash=slotHash,
                    operation=operation, rawdata=rawdata,
                    localID=localID, ID=ID, cstamp=cstamp
                ))
            except AssertionError as e:
                print(f'TX ASSERT FAIL {rawdata} {type(rawdata)}')
                raise e

        return transactions

    def pullRemoteTransactions(self):
        rawLastSyncedTx = self.getRawLastSyncedTx()
        server = self.getServer()
        result = requests.post(f"{server}/pull-transactions", json={
            'last_tx': rawLastSyncedTx
        }, headers={
            'Authorization': f"Bearer {self.access_token}"
        })

        needsRerender = False
        jsonResult = result.json()
        rawTransactions = jsonResult['transactions']

        for rawTx in rawTransactions:
            tx = Transaction(**rawTx)
            print('REMOTE-SYNC-TX', tx)
            item, rerender = self.syncTransaction(
                tx, commit=False, isLocalTx=False
            )

            needsRerender |= rerender

        self.commit()
        return needsRerender

    def isLocallyExisting(self, tx, verifyHash=True):
        assert tx.operation is not None
        assert tx.localID is not None
        assert tx.origin is not None

        print(f'PLAT {[self.username, self.server, tx.localID, tx.origin]}')

        self.cursor.execute("""
            SELECT slotHash
            FROM transactions WHERE 
                username = ? AND server = ? AND
                localID = ? AND origin = ? AND
                operation = ? AND cstamp = ?
        """, (
            self.username, self.server,
            tx.localID, tx.origin, tx.operation,
            tx.cstamp
        ))

        result = self.cursor.fetchall()
        if len(result) == 0:
            return False

        assert len(result) == 1
        slotHash = result[0][0]
        assert not verifyHash or (slotHash == tx.slotHash)
        return True

    def isLocallyExistingAndSynced(self, tx):
        raise NotImplemented

    def syncTransaction(
        self, tx, commit=False, isLocalTx=None,
        txCursor=None
    ):
        assert isinstance(tx, Transaction)

        if isLocalTx is None:
            isLocalTx = self.isLocallyExisting(tx)

        if not isLocalTx:
            # print('ON RETMOTE SYNC')
            item, rerender = self.onRemoteTxSync(
                tx, commit=False, txCursor=txCursor
            )
        else:
            # print('ON LOCALEE SYNC')
            item, rerender = self.onLocalTxSync(
                tx, commit=False, verifyLocal=False,
                txCursor=txCursor
            )

        if commit:
            self.commit()

        return item, rerender

    def getMatchingDay(self, epochDays):
        datestr = Day.toDatestring(epochDays)
        try:
            day = self.mapping[datestr]
            return day
        except KeyError:
            return None

    def setTxSync(
        self, tx, commit=False, enforce=False,
        cursor=None, useID=True, syncTxData=True
    ):
        # print(f'SEEETXSYNC {tx}')
        if cursor is None:
            cursor = self.cursor

        cursor.execute("""
            INSERT INTO syncs (
                localID, username, server, origin,
                localHash, operation, rawdata, syncHash,
                syncStamp, syncID
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            tx.localID, self.username, self.server,
            self.getDevice(), tx.slotHash, tx.operation, tx.rawdata,
            tx.syncHash, tx.syncStamp, tx.syncID
        ))

        if not syncTxData:
            return self.commit(commit)

        elif useID and tx.hasID():
            cursor.execute("""
                UPDATE transactions
                SET syncID = ?, syncHash = ?, syncStamp=?
                WHERE ID = ?
                LIMIT 1
            """, (
                tx.syncID, tx.syncHash, tx.syncStamp, tx.ID
            ))
        else:
            cursor.execute("""
                UPDATE transactions
                SET syncID = ?, syncHash = ?, syncStamp=?
                WHERE
                    localID = ? AND slotHash = ? AND
                    operation = ? AND origin = ? AND data = ?
                    AND cstamp = ?
                LIMIT 1
            """, (
                tx.syncID, tx.syncHash, tx.syncStamp,
                tx.localID, tx.slotHash, tx.operation,
                tx.origin, tx.rawdata, tx.cstamp
            ))

        if enforce:
            updatedRows = cursor.rowcount
            assert updatedRows > 0
            assert updatedRows <= 1

        self.commit(commit)

    def onLocalTxSync(
        self, tx, commit=False, verifyLocal=True,
        txCursor=None
    ):
        assert not verifyLocal or self.isLocallyExisting(tx)
        assert tx.origin == conf['ID']
        assert isinstance(tx, Transaction)
        assert tx.localID is not None
        assert tx.syncInfoFilled()

        item = None
        op = tx.operation
        updateStamp1 = self.stampMake()
        updateStamp2 = self.stampMake()
        updateStamp = updateStamp1
        dayMatched = False

        if tx.operation in tx.SLOT_TXS:
            item = newslot = TimeSlot(**tx.txdata)
            newslot.setID(tx.localID)
            newslot.setSyncData(tx)
            assert newslot.syncInfoFilled()
            # print('SLOTSET', tx.localID, newslot)

            day = self.getMatchingDay(newslot.epochDays)
            transacted, slot = day.slotTransact(newslot, op)
            self._slotTransact(
                commit=False, appendTx=False,
                slot=newslot, operation=tx.operation,
                updateStamp=updateStamp, enforce=True,
                slotUpdate=True, syncVerify=True,
                showTraceback=True
            )

        elif tx.operation == QTYPES.SWAP_SLOTS:
            rawslot1 = tx.txdata['slot1']
            rawslot2 = tx.txdata['slot2']
            newslot1 = TimeSlot(**rawslot1)
            newslot2 = TimeSlot(**rawslot2)

            day = self.getMatchingDay(newslot1.epochDays)
            assert newslot1.epochDays == newslot2.epochDays
            slot1 = day.slotFind(newslot1)
            slot2 = day.slotFind(newslot2)

            if (slot1 is not None) and (slot2 is not None):
                orderings = (newslot1.ordering, newslot2.ordering)
                newOrderings = (slot1.ordering, slot2.ordering)

                if orderings[::-1] == newOrderings:
                    day.slotSwap(slot1, slot2)
                elif orderings == newOrderings:
                    day.slotTransact(newslot1, QTYPES.EDIT_SLOT)
                    day.slotTransact(newslot2, QTYPES.EDIT_SLOT)

            else:
                if slot1 is None:
                    day.slotTransact(newslot1, QTYPES.MAKE_SLOT)
                if slot2 is None:
                    day.slotTransact(newslot2, QTYPES.MAKE_SLOT)

            newslot1.setSyncData(tx)
            newslot2.setSyncData(tx)
            assert newslot1.syncInfoFilled()
            assert newslot2.syncInfoFilled()

            self._swapTransact(
                newslot1, newslot2, commit=False, slotUpdate=True,
                appendTx=False, updateStamp1=updateStamp1,
                updateStamp2=updateStamp2, syncVerify=True
            )

        elif tx.operation == QTYPES.DAY_EDIT:
            item = day = Day(**tx.txdata)
            day.setID(tx.localID)
            day.setSyncData(tx)

            assert day.syncInfoFilled()
            dayMatched |= self.insertOrUpdateDay(
                day, commit=False, desync=False, dayEdit=False
            )

            self._dayTransact(
                day, commit=False, updateStamp=updateStamp,
                dayUpdate=True, appendTx=False, syncVerify=True,
                enforce=True
            )

        else:
            raise TypeError(f'UNKNOWN OPERATION {tx.operation}')

        self.setTxSync(
            tx, commit=False, cursor=txCursor
        )

        if commit:
            self.commit()

        return item, dayMatched

    def onRemoteTxSync(self, tx, commit=False, txCursor=None):
        assert self.username is not None
        assert self.server is not None

        try:
            assert tx.origin != conf['ID']
        except AssertionError as e:
            print(f"ORIGIN MISMATCH {tx.toExtraDict()} {tx.origin} {conf['ID']}")
            raise e

        assert isinstance(tx, Transaction)
        assert tx.localID is not None
        assert tx.syncInfoFilled()
        dayMatched = False
        item = None

        if tx.operation in tx.SLOT_TXS:
            newslot = TimeSlot(**tx.txdata)
            day = self.getMatchingDay(newslot.epochDays)
            if not (day is None):
                day.slotTransact(newslot, tx.operation)

            item = newslot

            if tx.operation == QTYPES.MAKE_SLOT:
                slotTxExecute = self.slotMake
            elif tx.operation == QTYPES.EDIT_SLOT:
                slotTxExecute = self.slotEdit
            elif tx.operation == QTYPES.DELETE_SLOT:
                slotTxExecute = self.slotDelete
            else:
                raise TypeError

            newslot.setSyncData(tx)
            # print(f'TX {tx} SLO {newslot}')
            assert newslot.syncInfoFilled()

            slotTxExecute(
                newslot, commit=False, desync=False,
                origin=tx.origin, syncVerify=True
            )

        elif tx.operation == QTYPES.SWAP_SLOTS:
            rawslot1 = tx.txdata['slot1']
            rawslot2 = tx.txdata['slot2']
            newslot1 = TimeSlot(**rawslot1)
            newslot2 = TimeSlot(**rawslot2)

            item = TimeSlot.SlotPair(newslot1, newslot2)
            assert newslot1.epochDays == newslot2.epochDays
            day = self.getMatchingDay(newslot1.epochDays)

            if day is not None:
                slot1 = day.slotFind(newslot1)
                slot2 = day.slotFind(newslot2)
                newslot1, newslot2 = slot1, slot2
                item = TimeSlot.SlotPair(slot1, slot2)
                day.slotSwap(slot1, slot2)

            newslot1.setSyncData(tx)
            newslot2.setSyncData(tx)
            assert newslot1.syncInfoFilled()
            assert newslot2.syncInfoFilled()

            swapHash, reverse = tx.buildSwapHash()
            if not reverse:
                newslot1.setID(tx.localID)
                self.slotSwapOrder(
                    newslot1, newslot2, commit=False, desync=False,
                    origin=tx.origin, syncVerify=True
                )

        elif tx.operation == QTYPES.DAY_EDIT:
            item = day = Day(**tx.txdata)
            day.setSyncData(tx)

            assert day.syncInfoFilled()
            dayMatched |= self.insertOrUpdateDay(
                day, commit=False, desync=False, origin=tx.origin,
                syncVerify=True, dayEdit=True
            )

        else:
            raise TypeError(f'UNKNOWN OPERATION {tx.operation}')

        self.setTxSync(
            tx, commit=False, cursor=txCursor,
            syncTxData=False
        )

        if commit:
            self.commit()

        return item, dayMatched

    def insertOrUpdateDay(
        self, day, commit=True, desync=True, dayEdit=True,
        defer=True, origin=None, syncVerify=False,
        updateStamp=None
    ):
        # print('INSERT UPDATE DATA', dayEdit)
        dayMatched = False
        if len(self.days) == 0:
            self.chainDay(day)

        elif self.days[0].getEpochDays() > day.getEpochDays():
            firstDay = self.days[0]

            while firstDay.getEpochDays() > day.getEpochDays() + 1:
                epochDays = firstDay.getEpochDays() - 1
                self.revChainDay(TimeDay.Day(
                    date=epochDays, reasons=[], debt=None,
                    fake=True, editable=True, asEpochDays=True,
                    stamp=True
                ))

                firstDay = self.days[0]

            assert firstDay.getEpochDays() == day.getEpochDays() + 1
            self.revChainDay(day)

        elif day.getEpochDays() > self.days[-1].getEpochDays():
            lastDay = self.days[-1]

            while lastDay.getEpochDays() < day.getEpochDays() - 1:
                epochDays = lastDay.getEpochDays() + 1
                self.chainDay(TimeDay.Day(
                    date=epochDays, reasons=[], debt=None,
                    fake=True, editable=True, asEpochDays=True,
                    stamp=True
                ))

                lastDay = self.days[-1]

            assert lastDay.getEpochDays() == day.getEpochDays() - 1
            self.chainDay(day)

        else:
            currentDay = self.mapping[day.date]
            currentDay.updateToMatch(day, defer=defer)
            dayMatched = True

        if dayEdit:
            self.dayEdit(
                day, commit=False, desync=desync,
                origin=origin, syncVerify=syncVerify,
                updateStamp=updateStamp
            )

        if commit:
            self.commit()

        return dayMatched

    def pushLocalTransactions(self):
        # input(f'PUSH-LOCAL-START')
        startTime = time.time()
        unsyncedTxs = self.getUnsyncedLocalTxs()
        lastSyncedTx = self.getLastSyncedTx()
        syncedRawTxs, txBatch = [], []
        rerenderNeeded = False
        syncedTxs = []

        for k in range(len(unsyncedTxs)):
            unsyncedTx = unsyncedTxs[k]
            txBatch.append(unsyncedTx)
            isLastTx = k == len(unsyncedTxs) - 1

            if len(txBatch) >= self.BATCH_SIZE or isLastTx:
                results = self.pushLocalBatch(
                    lastSyncedTx, txBatch, commit=False
                )

                lastSyncedTx, syncedTxBatch, rerender = results
                rerenderNeeded |= rerender
                # print(f'LAST-SYNC-TX {k} {lastSyncedTx}')
                syncedTxs.extend(syncedTxBatch)
                txBatch.clear()

        self.commit()
        input('LOCAL PUSH END')
        assert len(txBatch) == 0
        endTime = time.time()
        duration = round(endTime - startTime, 3)
        print(f'push time taken {duration}s')
        return rerenderNeeded

    def profilePushLocalBatch(self, *args, **kwargs):
        profiler = cProfile.Profile()
        result = profiler.runcall(self.pushLocalBatch, *args, **kwargs)
        stamp = int(Datetime.now().timestamp())
        profiler.dump_stats(f'profiles/myprofile-{stamp}.record')
        raise NotImplementedError

    def pushLocalBatch(
        self, lastSyncedTx, txBatch, commit=False
    ):
        self.ban()
        cursorAccum = Accumulator(self.database.cursor())
        rawTxBatch = [tx.toExtraDict() for tx in txBatch]
        rawLastSyncedTx = self.getRawLastSyncedTx(lastSyncedTx)
        headers = {'Authorization': f"Bearer {self.access_token}"}
        server = self.getServer()

        url = f"{server}/push-transactions"
        result = requests.post(url, json={
            'transactions': rawTxBatch, 'last_tx': rawLastSyncedTx
        }, headers=headers)

        jsonResult = result.json()
        if jsonResult['caughtup'] is False:
            raise TxMismatchError

        needsRerender = False
        syncRawBatch = jsonResult['transactions']
        rawLastSyncedTx = syncRawBatch[-1]
        lastSyncedTx = Transaction(**rawLastSyncedTx)
        syncedTxBatch = []

        for k in range(len(syncRawBatch)):
            syncRawTx = syncRawBatch[k]
            tx = txBatch[k]

            localID = int(syncRawTx['localID'])
            assert localID == tx.localID
            tx.fillSyncInfo(
                syncHash=syncRawTx['syncHash'],
                syncID=int(syncRawTx['syncID']),
                syncStamp=int(syncRawTx['syncStamp'])
            )

            # print(f"SYNC-LOCAL-PUSH {tx}")
            syncedTxBatch.append(tx)
            item, rerender = self.syncTransaction(
                tx, commit=False, isLocalTx=True,
                txCursor=cursorAccum
            )

            needsRerender |= rerender

        cursorAccum.executeAll()

        self.unban()
        self.commit(commit)

        return lastSyncedTx, syncedTxBatch, needsRerender

    def getLatestServerTx(self):
        # {'lastTx': None, 'success': True, 'valid': True}
        if not self.isAuthenticated():
            raise NotAuthenticated

        if self.lastTokenRefresh is None:
            ping_result, ping_success = self.serverTokenRefresh()
            if not ping_success:
                return ServerPingFailed

        assert self.lastTokenRefresh is not None
        server = self.getServer()
        result = requests.post(f"{server}/last-update", json={
            'username': self.username,
            'access_token': self.access_token,
            'device': conf["ID"]
        }, headers={
            'Authorization': f"Bearer {self.access_token}"
        })

        print("PING-RES", result.text)

        jsonResult = result.json()
        if 'valid' not in jsonResult:
            self.logoutLocal()
        elif not jsonResult['valid']:
            self.forgetCredentials()

        return jsonResult

    def serverPing(self):
        if not self.isAuthenticated():
            return False

        if self.lastTokenRefresh is None:
            ping_result, ping_success = self.serverTokenRefresh()
            raise ServerPingFailed

        assert self.lastTokenRefresh is not None
        server = self.patchAddress(self.server)
        result = requests.post(f"{server}/ping", json={
            'username': self.username,
            'access_token': self.access_token,
            'device': conf["ID"]
        }, headers={
            'Authorization': f"Bearer {self.access_token}"
        })

        jsonResult = result.json()
        print("PING-RES", result.text, jsonResult)
        if 'valid' not in jsonResult:
            self.logoutLocal()
        elif not jsonResult['valid']:
            self.forgetCredentials()

        return result

    def forgetCredentials(self):
        self.access_token = None
        self.refresh_token = None
        self.cursor.execute("""
            UPDATE users
            SET refreshToken = '', accessToken = ''
            WHERE username = ?
            AND server = ?
        """, (self.username, self.server))

    def loadCredentials(self):
        self.cursor.execute("""
            SELECT
                server, username, accessToken,
                refreshToken, passlength
            FROM users JOIN servers USING(username)
            ORDER BY users.priority, servers.priority
            DESC LIMIT 1
        """)

        result = self.cursor.fetchone()
        if result is None:
            self.refresh_token = None
            self.access_token = None
            self.username = None
            self.server = None
            return False

        # print("RES", result)
        server, username, accessToken, refreshToken, plength = result
        refreshToken = None if refreshToken == '' else refreshToken
        accessToken = None if accessToken == '' else accessToken
        username = None if username == '' else username
        server = None if server == '' else server

        server = self.patchAddress(server)

        self.refresh_token = refreshToken
        self.access_token = accessToken
        self.username = username
        self.server = server
        self.passlength = plength
        self.coverAccount()
        return True

    def _makeDayAssigner(self, rawSlotMapping):
        slotMapping = rawSlotMapping

        def assignRawSlots(day):
            # assert len(day.timeSlots) == 0
            epochDays = day.getEpochDays()
            rawSlots = []

            if epochDays in slotMapping:
                rawSlots = slotMapping[epochDays]

            for rawSlot in rawSlots:
                assert rawSlot[7] == 'FALSE'
                day.addRawSlot({
                    'stamp': rawSlot[1],
                    'name': rawSlot[2],
                    'duration': rawSlot[3],
                    'surplus': rawSlot[4],
                    'ID': rawSlot[5],
                    'ordering': rawSlot[6],
                    'deleted': False
                })

            return day

        return assignRawSlots

    def readDatabase(self, databaseFile=None):
        startTime = time.time()
        self.loadingFile = False
        self.openDatabase(databaseFile)
        self.loadCredentials()

        self.cursor.execute("""
            SELECT 
                ID, epochDays, status, comment,
                syncID, syncHash, syncStamp, stamp
            FROM days ORDER BY epochDays
        """)

        days = []
        rawDays = self.cursor.fetchall()
        prevEpochDays = -1

        # print("RAWDAYS", rawDays)
        for rawDay in rawDays:
            (ID, epochDays, status, comment,
                syncID, syncHash, syncStamp, stamp
            ) = rawDay

            # print("RAWDAY", rawDay)
            if status in ('0', '1'):
                status = {'0': False, '1': True}[status]

            day = TimeDay.Day(
                ID=ID, fake=False, editable=True, date=epochDays,
                reasons=comment, valid=status, debt=None,
                syncID=syncID, syncHash=syncHash, syncStamp=syncStamp,
                asEpochDays=True, stamp=stamp
            )

            # print(day)
            days.append(day)
            assert epochDays > prevEpochDays
            prevEpochDays = epochDays

        # self.validateDays(days)
        rawSlotMapping = self.readRawSlots()
        callback = self._makeDayAssigner(rawSlotMapping)
        days = self.patchDays(days, editable=True, callback=callback)
        self.assignDays(days)

        self.loadingFile = True
        endTime = time.time()
        duration = round(endTime - startTime, 2)
        print(f'READ DB DONE {duration}s')
        return days

    def readRawSlots(self):
        self.cursor.execute("""
            SELECT 
                epochDays, stamp, title, duration,
                surplus, ID, ordering, deleted
            FROM timeslots 
            WHERE deleted = "FALSE" AND (
                (username = ? AND server = ?) OR
                (username IS NULL OR server IS NULL)
            ) ORDER BY epochDays, ordering, stamp, ID
        """, (self.username, self.server))

        rawSlots = self.cursor.fetchall()
        rawSlotMapping = {}

        for rawSlot in rawSlots:
            epochDays = int(rawSlot[0])
            if epochDays not in rawSlotMapping:
                rawSlotMapping[epochDays] = []

            rawSlotMapping[epochDays].append(rawSlot)

        return rawSlotMapping

    def slotEdit(
        self, slot, commit=True, desync=True,
        origin=None, syncVerify=False
    ):
        origin = self.device if origin is None else origin

        assert isinstance(slot, TimeSlot)
        assert slot.ordering > 128
        slot.desync(desync=desync)

        operation = QTYPES.EDIT_SLOT
        slotHash = slot.getHash(operation)
        cursor = self.database.cursor()
        slotStamp = self.stampMake()

        self._slotTransact(
            slot=slot, operation=operation,
            updateStamp=slotStamp, slotHash=slotHash,
            cursor=cursor, commit=False, slotUpdate=True,
            origin=origin, syncVerify=syncVerify
        )

        if commit:
            self.commit()

    def _dayMake(
        self, day, ignoreFake=False, commit=True,
        desync=True, origin=None, syncVerify=False,
        rejectDefault=True
    ):
        if rejectDefault and day.isDefault():
            return day

        origin = self.device if origin is None else origin
        day.desync(desync=desync)

        assert ignoreFake or day.getIsFake()
        assert type(commit) is bool
        updateStamp = self.stampMake()
        maxID = self.dayLastID

        if (not self.assumeID) or (self.dayLastID is None):
            self.cursor.execute('SELECT MAX(ID) FROM days LIMIT 1')
            maxID = self.cursor.fetchone()[0]
            maxID = 1 if maxID is None else int(maxID)
            self.dayLastID = maxID

        ID = maxID + 1
        day.setID(ID)

        operation = QTYPES.DAY_EDIT
        dayHash = day.getHash(operation)
        reasons = day.getReasons()
        dayStatus = day.getStatus()
        epochDays = day.getEpochDays()
        stamp = day.getStamp()

        self.cursor.execute("""
            INSERT INTO days (
                ID, epochDays, stamp, updateStamp, status,
                comment, dayHash, origin, username, server,
                syncID, syncHash, syncStamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ID, epochDays, stamp, updateStamp, dayStatus,
            reasons, dayHash, origin, self.username, self.server,
            day.syncID, day.syncHash, day.syncStamp
        ))

        self._dayTransact(
            day, commit=False, updateStamp=updateStamp,
            operation=operation, dayUpdate=False,
            appendTx=True, syncVerify=syncVerify,
            origin=origin
        )

        day.unfake()
        if commit:
            self.commit()

        self.dayLastID += 1
        return day

    def dayEdit(
        self, day, commit=True, ignoreFake=False,
        desync=True, origin=None, syncVerify=False,
        updateStamp=None
    ):
        origin = self.device if origin is None else origin
        day.desync(desync=desync)

        if day.getIsFake():
            self._dayMake(
                day, ignoreFake=ignoreFake, commit=commit,
                desync=desync, syncVerify=syncVerify,
                origin=origin
            )

            return day

        assert not day.getIsFake() and day.ID is not None
        operation = QTYPES.DAY_EDIT
        if updateStamp is None:
            updateStamp = self.stampMake()

        self._dayTransact(
            day, commit=False, updateStamp=updateStamp,
            operation=operation, dayUpdate=True,
            appendTx=True, syncVerify=syncVerify,
            origin=origin
        )

        if commit:
            self.commit()

        return day

    def _dayTransact(
        self, day, operation=None, updateStamp=None,
        dayHash=None, cursor=None, commit=False,
        dayUpdate=False, appendTx=True, enforce=False,
        origin=None, syncVerify=False
    ):
        origin = self.device if origin is None else origin

        if cursor is None:
            cursor = self.cursor
        if updateStamp is None:
            updateStamp = self.stampMake()
        if operation:
            operation = QTYPES.DAY_EDIT

        computed = day.getHash(operation)

        if syncVerify:
            assert day.syncInfoFilled()
        if dayHash is None:
            dayHash = computed

        reasons = day.getReasons()
        epochDays = day.getEpochDays()
        dayStatus = day.getRawValid()
        ID = day.getID()

        try:
            assert dayHash == computed
        except AssertionError as e:
            print('HASH ASSERT FAILED')
            print(dayHash, computed, operation, day.toDict())
            raise e

        if appendTx:
            cursor.execute("""
                INSERT INTO transactions (
                    localID, stamp, slotHash, operation, origin,
                    data, txItem, username, server,
                    cstamp, syncID, syncHash, syncStamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ID, updateStamp, dayHash, operation, origin,
                day.encode(), QTYPES.DAY, self.username, self.server,
                day.stamp, day.syncID, day.syncHash, day.syncStamp
            ))

        if dayUpdate:
            try:
                assert type(day.ID) is int
            except AssertionError as e:
                print(f'SLOT ASSET {day}')
                raise e

            cursor.execute("""
                UPDATE days SET
                    epochDays = ?, updateStamp = ?, status = ?,
                    comment = ?, dayHash = ?, origin = ?,
                    username = ?, server = ?,
                    syncID = ?, syncHash = ?, syncStamp = ?
                WHERE ID = ?
            """, (
                epochDays, updateStamp, dayStatus,
                reasons, dayHash, origin,
                self.username, self.server,
                day.syncID, day.syncHash, day.syncStamp, ID
            ))

            try:
                updatedRows = cursor.rowcount
                assert not enforce or updatedRows > 0
                assert updatedRows <= 1
            except AssertionError as e:
                print(f'RNOT-UPDATED {day}')
                raise e

        if commit:
            self.commit()

    def slotMaxID(self):
        cursor = self.database.cursor()
        cursor.execute("SELECT MAX(ID) FROM timeslots LIMIT 1")
        maxID = cursor.fetchone()[0]
        maxID = 0 if maxID is None else maxID
        maxID = int(maxID)
        return maxID

    def slotRawMake(
        self, epochDays, title, duration, surplus,
        saved=True, parentDay=None, tieToParent=False,
        stamp=None, ordering=None, commit=True, desync=True
    ):
        assert type(commit) is bool

        if parentDay is not None and parentDay.getIsFake():
            self.dayEdit(parentDay)
        if stamp is None:
            stamp = self.stampMake()
        if ordering is None:
            ordering = stamp

        slot = TimeSlot(
            parentDay=parentDay, name=title,
            epochDays=epochDays, duration=duration,
            surplus=surplus, stamp=stamp, ordering=ordering,
            tieToParent=tieToParent, saved=saved
        )

        if saved:
            self.slotMake(slot, commit=commit, desync=desync)

        return slot

    @property
    def device(self):
        return self.getDevice()

    def slotMake(
        self, slot, commit=True, desync=True,
        origin=None, syncVerify=False
    ):
        # print(f'{slot}')
        origin = self.device if origin is None else origin

        assert slot.saved
        assert slot.ordering > 128
        slot.desync(desync=desync)

        operation = QTYPES.MAKE_SLOT
        updateStamp = self.stampMake()
        cursor = self.database.cursor()
        maxID = self.slotLastID

        if (not self.assumeID) or (self.slotLastID is None):
            cursor.execute('SELECT MAX(ID) FROM timeslots LIMIT 1')
            maxID = cursor.fetchone()[0]
            maxID = 1 if maxID is None else int(maxID)
            self.slotLastID = maxID

        saved = "TRUE" if slot.saved else "FALSE"
        if slot.ID is None:
            slot.setID(maxID + 1)

        slotHash = slot.getHash(operation)
        cursor.execute("""
            INSERT INTO timeslots (
                ID, epochDays, stamp, origin, title, duration,
                surplus, saved, ordering, updateStamp, slotHash,
                syncID, syncHash, syncStamp, username, server
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            slot.ID, slot.epochDays, slot.stamp, origin,
            slot.name, slot.getDuration(seconds=True), slot.surplus,
            saved, slot.ordering, updateStamp, slotHash,
            slot.syncID, slot.syncHash, slot.syncStamp,
            self.username, self.server
        ))

        self._slotTransact(
            slot=slot, operation=operation,
            updateStamp=updateStamp, slotHash=slotHash,
            cursor=cursor, commit=False, origin=origin,
            syncVerify=syncVerify, slotUpdate=False
        )

        if commit is True:
            self.commit()

        self.slotLastID += 1
        return slot

    def slotEditOrMake(self, slot, *args, **kwargs):
        if slot.saved:
            self.slotEdit(slot, *args, **kwargs)
        else:
            slot.save()
            self.slotMake(slot, *args, **kwargs)

    def _slotTransact(
        self, slot, operation, updateStamp,
        slotHash=None, cursor=None, commit=False,
        slotUpdate=False, appendTx=True, enforce=True,
        origin=None, syncVerify=False, showTraceback=False
    ):
        assert isinstance(slot, TimeSlot)
        origin = self.device if origin is None else origin
        assert type(slotUpdate) is bool
        computed = slot.getHash(operation)

        if syncVerify:
            try:
                assert slot.syncInfoFilled()
            except AssertionError as e:
                print(f'SLOT NO SYNC {slot}')
                raise e

        if cursor is None:
            cursor = self.database.cursor()
        if slotHash is None:
            slotHash = computed

        try:
            assert slotHash == computed
        except AssertionError as e:
            print('HASH ASSERT FAILED')
            print(slotHash, computed, operation, slot.toDict())
            raise e

        if appendTx:
            txItem = QTYPES.TIMESLOT
            cursor.execute("""
               INSERT INTO transactions (
                   localID, stamp, slotHash, operation, origin,
                   data, txItem, username, server,
                   cstamp, syncID, syncHash, syncStamp
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ? ,?, ? ,?, ?)
            """, (
                slot.ID, updateStamp, slotHash, operation, origin,
                slot.encode(), txItem, self.username, self.server,
                slot.stamp, slot.syncID, slot.syncHash, slot.syncStamp
            ))

        if slotUpdate is True:
            try:
                assert type(slot.ID) is int
            except AssertionError as e:
                print(f'SLOT ASSET {slot}')
                raise e

            if showTraceback:
                # traceback.print_stack()
                print('SLOFFY', syncVerify, slot, (
                    slotHash, slot.stamp, slot.name, slot.duration,
                    slot.surplus, slot.ordering, updateStamp,
                    slot.syncID, slot.syncHash, slot.syncStamp,
                    slot.ID
                ))

                # input(f'_SLOT_TRANSACT {slot} {syncVerify}')

            cursor.execute("""
                UPDATE timeslots
                SET
                    slotHash = ?, stamp = ?, title = ?,
                    duration = ?, surplus = ?, ordering = ?,
                    updateStamp = ?, syncID = ?, syncHash = ?,
                    syncStamp = ?
                WHERE ID = ?
            """, (
                slotHash, slot.stamp, slot.name, slot.duration,
                slot.surplus, slot.ordering, updateStamp,
                slot.syncID, slot.syncHash, slot.syncStamp,
                slot.ID
            ))

            try:
                updatedRows = cursor.rowcount
                assert not enforce or updatedRows > 0
                assert updatedRows <= 1
            except AssertionError as e:
                print(f'RNOT-UPDATED {slot}')
                raise e

        if commit is True:
            self.commit()

    def slotDelete(
        self, slot, commit=True, desync=True,
        origin=None, syncVerify=False
    ):
        origin = self.device if origin is None else origin

        slot.desync(desync=desync)
        operation = QTYPES.DELETE_SLOT
        assert slot.deleted
        stamp = self.stampMake()

        slotHash = slot.getHash(operation)
        self.cursor.execute("""
            UPDATE timeslots
            SET 
                deleted = 'TRUE', slotHash = ?, updateStamp = ?,
                syncID = ?, syncHash = ?, syncStamp = ?
            WHERE ID = ?
        """, (
            slotHash, stamp, slot.syncID, slot.syncHash,
            slot.syncStamp, slot.ID
        ))

        self._slotTransact(
            slot=slot, operation=operation,
            updateStamp=stamp, slotHash=slotHash,
            origin=origin, syncVerify=syncVerify
        )

        if commit:
            self.commit()

    def slotSwapOrder(
        self, oldSlot, newSlot, commit=True, desync=True,
        origin=None, syncVerify=False
    ):
        origin = self.device if origin is None else origin
        oldSlot.desync(desync=desync)
        newSlot.desync(desync=desync)

        prevOrdering = oldSlot.ordering
        ordering = newSlot.ordering
        operation = QTYPES.SWAP_SLOTS
        cursor = self.database.cursor()

        cursor.execute("""
            UPDATE timeslots
            SET ordering = CASE
                WHEN ordering = ? THEN ?
                WHEN ordering = ? THEN ?
            END
            WHERE ordering in (?, ?)
        """, (
            ordering, 1, prevOrdering, 2,
            ordering, prevOrdering
        ))

        cursor.execute("""
            UPDATE timeslots
            SET ordering = CASE
                WHEN ordering = ? THEN ?
                WHEN ordering = ? THEN ?
            END
            WHERE ordering in (?, ?)
        """, (
            2, ordering, 1, prevOrdering,
            2, 1
        ))

        self._swapTransact(
            oldSlot, newSlot, operation=operation,
            commit=False, slotUpdate=True, origin=origin,
            syncVerify=syncVerify
        )

        if commit:
            self.commit()

    def _swapTransact(
        self, slot1, slot2, operation=None,
        swapHash=None, cursor=None, commit=False,
        updateStamp1=None, updateStamp2=None,
        slotUpdate=False, appendTx=True,
        enforce=False, origin=None,
        syncVerify=False
    ):
        origin = self.device if origin is None else origin

        if updateStamp1 is None:
            updateStamp1 = self.stampMake()
        if updateStamp2 is None:
            updateStamp2 = self.stampMake()

        if syncVerify:
            assert slot1.syncInfoFilled()
            assert slot2.syncInfoFilled()

        assert updateStamp1 != updateStamp2
        encoding, computed = TimeSlot.getSwapHash(
            slot1, slot2, header=operation
        )

        if cursor is None:
            cursor = self.cursor
        if operation is None:
            operation = QTYPES.SWAP_SLOTS
        if swapHash is None:
            swapHash = computed

        assert swapHash == computed

        if slotUpdate:
            cursor.executemany("""
                UPDATE timeslots 
                SET 
                    slotHash = ?, updateStamp = ?,
                    syncID = ?, syncHash = ?, syncStamp = ?
                WHERE stamp = ?
            """, ((
                 swapHash, updateStamp1, slot1.syncID,
                 slot1.syncHash, slot1.syncStamp, slot1.stamp
             ), (
                 swapHash, updateStamp2, slot2.syncID,
                 slot2.syncHash, slot2.syncStamp, slot2.stamp
            )))

            updatedRows = self.cursor.rowcount
            assert not enforce or updatedRows > 0
            assert updatedRows <= 2

        if appendTx:
            txItem = QTYPES.TIMESLOT
            ustamp1, ustamp2 = updateStamp1, updateStamp2
            cstamp = slot1.stamp

            cursor.executemany("""
                INSERT INTO transactions (
                    localID, stamp, slotHash, operation, origin,
                    data, txItem, username, server,
                    cstamp, syncID, syncHash, syncStamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ? ,?, ?, ?, ?, ?)
            """, ((
                 slot1.ID, ustamp1, swapHash, operation, origin,
                 encoding, txItem, self.username, self.server,
                 cstamp, slot1.syncID, slot1.syncHash, slot1.syncStamp
             ), (
                 slot2.ID, ustamp2, swapHash, operation, origin,
                 encoding, txItem, self.username, self.server,
                 cstamp, slot2.syncID, slot2.syncHash, slot2.syncStamp
             )))

        if commit:
            self.commit()

        time.sleep(0.001)


class TxMismatchError(Exception):
    pass


class ServerPingFailed(Exception):
    pass


class NotAuthenticated(Exception):
    pass


if __name__ == '__main__':
    hist = History()
    hist.readDatabase('history.db')
    # days = hist.read()
    # for day in days:
    #    print(day['slots'],day['half-slots'])
