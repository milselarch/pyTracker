import ServerDatabase
from Transaction import Transaction

import datetime
import sqlite3
import time
import json

import CmdTypes
import TxtHistory
import TimeSlot
import TimeDay
import mTypes
import requests
import config

QTYPES = CmdTypes.CmdTypes
Datetime = datetime.datetime

conf = config.config()
TimeSlot = TimeSlot.TimeSlot
Day = TimeDay.Day


class History(TxtHistory.History):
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

        self.server = None
        self.username = None
        self.access_token = None
        self.refresh_token = None
        self.server_has_tx = None
        self.passlength = 8
        self.days = []

    def getDevice(self):
        return conf["ID"]

    def getServer(self):
        return self.patchAddress(self.server)

    def isAuthenticated(self):
        return self.access_token is not None

    def isDatabaseLoaded(self):
        return self.lastFilename.endswith('.db')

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
        self.server_has_tx = None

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
                INSERT INTO servers (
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

    def stampMake(self):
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

    def commit(self):
        self.database.commit()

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
            UNIQUE (username, server, localID)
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
            
            FOREIGN KEY (syncID, syncHash, username, server)
            REFERENCES syncs(syncID, hash, username, server),
            CHECK(saved IN ('TRUE', 'FALSE')),
            CHECK(deleted IN ('TRUE', 'FALSE')),
            UNIQUE(syncID, server)
            );

        CREATE TABLE IF NOT EXISTS days(
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            epochDays INTEGER NOT NULL,
            stamp INTEGER NOT NULL,
            updateStamp INTEGER UNIQUE NOT NULL,
            status VARCHAR(64) NOT NULL,
            comment VARCHAR(2048) DEFAULT "" NOT NULL,
            dayHash	VARCHAR(512) DEFAULT "" NOT NULL,
            
            username VARCHAR(128) DEFAULT NULL,
            server VARCHAR (512) DEFAULT NULL,
            syncHash VARCHAR(512) DEFAULT NULL,
            syncID INTEGER DEFAULT NULL,
            syncStamp INTEGER DEFAULT NULL,
            
            FOREIGN KEY (syncID, syncHash, username, server)
            REFERENCES syncs(syncID, hash, username, server),
            UNIQUE(epochDays, stamp, username, server),
            UNIQUE(syncID, server)
            );

        CREATE TABLE IF NOT EXISTS transactions(
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            stamp INTEGER UNIQUE NOT NULL,
            syncStamp INTEGER DEFAULT NULL,
            localID INTEGER NOT NULL,
            origin VARCHAR (512) NOT NULL,
            slotHash VARCHAR(512) DEFAULT "" NOT NULL,
            operation VARCHAR(128) NOT NULL,
            data TEXT NOT NULL,
            
            username VARCHAR(128) DEFAULT NULL,
            server VARCHAR (512) DEFAULT NULL,
            syncHash VARCHAR(512) DEFAULT NULL,
            syncID INTEGER DEFAULT NULL,
            
            FOREIGN KEY (syncID, syncHash, username, server)
            REFERENCES syncs(syncID, hash, username, server),
            FOREIGN KEY (localID) REFERENCES timeslots(ID),
            FOREIGN KEY (server) REFERENCES servers(server),
            FOREIGN KEY (username) REFERENCES users(username),
            UNIQUE (username, server, syncStamp),
            UNIQUE (username, server, syncHash),
            UNIQUE(syncID, server)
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

    def coverDays(self):
        self.cursor.execute("""
            SELECT 
                ID, epochDays, status, comment,
                syncID, syncHash, syncStamp
            FROM days WHERE NOT (
                (status = 'F' OR comment = '')
            ) AND dayHash = ''
        """)

        while True:
            row = self.cursor.fetchone()
            if row is None:
                break

            (ID, epochDays, status, comment,
                sID, sHash, syncStamp
            ) = row

            if status == '1' or status == '0':
                status = bool(int(status))

            day = TimeDay.Day(
                date=epochDays, reasons=comment, valid=status,
                asEpochDays=True, syncID=sID, syncHash=sHash,
                syncStamp=syncStamp
            )

            self.dayEdit(day, commit=False)

        self.database.commit()

    def coverTransactions(self):
        # create txs for slots without txs
        self.coverDays()

        slotsUnmade = self._selectUnmadeSlots()
        for timeslot in slotsUnmade:
            self._slotTransact(
                timeslot, operation=QTYPES.MAKE_SLOT,
                updateStamp=timeslot.stamp,
                slotHash=timeslot.slotHash,
                commit=False
            )

        self.database.commit()

        slotsUnupdated = self._selectUnupdatedSlots()
        for timeslot in slotsUnupdated:
            self.slotEdit(timeslot, commit=False)

        self.database.commit()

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

        self.database.commit()
        self.lastTokenRefresh = time.clock()
        return json_result, True

    def serverUpdate(self):
        lastServerTx = None

        if self.server_has_tx is None:
            response = self.getLatestServerTx()
            print('LATEST-TX-RESP', response)
            lastServerTx = response['lastTx']

        if lastServerTx is None:
            # server has no transactions
            self.server_has_tx = False
            return self.pushLocalTransactions()

        assert self.server_has_tx
        assert lastServerTx is not None
        self.server_has_tx = True
        lastServerTx = Transaction(**lastServerTx)
        lastSyncedTx = self.getLastSyncedTx()

        if lastServerTx.syncID > lastSyncedTx.syncID:
            # local database lags server syncs
            # pull server transactions before pushing
            self.pullRemoteTransactions()

        assert lastServerTx.syncID >= lastSyncedTx.syncID
        return self.pushLocalTransactions()

    def getLastSyncedTx(self):
        self.cursor.execute("""
            SELECT 
                localID, origin, slotHash, operation,
                data, syncID, syncHash, syncStamp
            FROM transactions WHERE 
                syncHash IS NOT NULL AND
                username = ? AND server = ?
            ORDER BY stamp DESC LIMIT 1
        """, (self.username, self.server))

        row = self.cursor.fetchone()
        if row is None:
            return None

        (localID, origin, lHash, ops,
            data, SID, sHash, stamp
        ) = row

        transaction = Transaction(
            origin, lHash, ops, data, syncID=SID,
            syncHash=sHash, syncStamp=stamp
        )

        return transaction

    def getRawLastSyncedTx(self):
        synctx = self.getLastSyncedTx()
        if synctx is not None:
            return synctx.toExtraDict()
        else:
            return None

    def getUnsyncedLocalTxs(self):
        self.cursor.execute("""
            SELECT
                ID, origin, slotHash, operation, data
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

            localID, origin, slotHash, operation, rawdata = row
            transactions.append(Transaction(
                origin=origin, slotHash=slotHash, operation=operation,
                rawdata=rawdata, localID=localID
            ))

        return transactions

    def pullRemoteTransactions(self):
        rawLastSyncedTx = self.getRawLastSyncedTx()
        server = self.getServer()
        result = requests.post(f"{server}/pull-transactions", json={
            'last_tx': rawLastSyncedTx
        }, headers={
            'Authorization': f"Bearer {self.access_token}"
        })

        jsonResult = result.json()
        transactions = jsonResult['transactions']
        for tx in transactions:
            self.syncRemoteTransaction(tx, commit=False)

        self.database.commit()

    def getMatchingDay(self, epochDays):
        datestr = Day.toDatestring(epochDays)
        day = self.mapping[datestr]
        return day

    def syncRemoteTransaction(self, tx, commit=True):
        assert isinstance(tx, Transaction)
        assert tx.localID is not None
        assert tx.syncInfoFilled()
        item = None

        if tx.operation in tx.SLOT_TXS:
            newslot = TimeSlot(**tx.rawdata)
            day = self.getMatchingDay(newslot.epochDays)

            if tx.origin == conf['ID']:
                # sync transaction issued from current machine
                slot = day.slotFind(newslot)
                slot.updateToMatch(newslot)
            else:
                day.slotTransact(newslot, tx.operation)
                slot = newslot

            item = slot

            if tx.operation == QTYPES.MAKE_SLOT:
                self.slotMake(slot, commit=False, desync=False)
            elif tx.operation == QTYPES.EDIT_SLOT:
                self.slotEdit(slot, commit=False, desync=False)
            elif tx.operation == QTYPES.DELETE_SLOT:
                self.slotDelete(slot, commit=False, desync=False)
            else:
                raise TypeError

        elif tx.operation == QTYPES.SWAP_SLOTS:
            rawslot1 = tx.rawdata['slot1']
            rawslot2 = tx.rawdata['slot2']
            newslot1 = TimeSlot(**rawslot1)
            newslot2 = TimeSlot(**rawslot2)

            assert newslot1.epochDays == newslot2.epochDays
            day = self.getMatchingDay(newslot1.epochDays)
            slot1 = day.slotFind(newslot1)
            slot2 = day.slotFind(newslot2)
            day.slotSwap(slot1, slot2)

            self.slotSwapOrder(newslot1, newslot2)
            item = TimeSlot.SlotPair(slot1, slot2)

        elif tx.operation == QTYPES.DAY_EDIT:
            day = Day(**tx.rawdata)

            if len(self.days) > 0:
                lastDay = self.days[-1]

                while lastDay.getEpochDays() < day.getEpochDays() - 1:
                    epochDays = lastDay.getEpochDays() + 1
                    self.chainDay(TimeDay.Day(
                        date=epochDays, reasons=[], debt=None,
                        fake=True, editable=True, asEpochDays=True
                    ))

                    lastDay = self.days[-1]

                assert lastDay.getEpochDays() == day.getEpochDays() - 1
                self.dayEdit(day, commit=False, desync=True)

            self.chainDay(day)
            item = day

        self.cursor.execute("""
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

        self.cursor.execute("""
            UPDATE transactions
            SET syncID = ?, syncHash = ?, syncStamp=?
            WHERE
                localID = ? AND slotHash = ? AND
                operation = ? AND origin = ? AND data = ?
            LIMIT 1
        """, (
            tx.syncID, tx.syncHash, tx.syncStamp,
            tx.localID, tx.slotHash, tx.operation,
            tx.origin, tx.rawdata
        ))

        if commit:
            self.database.commit()

        return item

    def pushLocalTransactions(self):
        unsyncedTxs = self.getUnsyncedLocalTxs()
        rawLastSyncedTx = self.getRawLastSyncedTx()
        server = self.getServer()

        headers = {'Authorization': f"Bearer {self.access_token}"}
        syncedRawTxs, rawTxBatch = [], []

        for k in range(len(unsyncedTxs)):
            unsyncedTx = unsyncedTxs[k]
            rawTxBatch.append(unsyncedTx.toExtraDict())

            if len(rawTxBatch) >= 100:
                url = f"{server}/push-transactions"
                result = requests.post(url, json={
                    'transactions': rawTxBatch,
                    'last_tx': rawLastSyncedTx
                }, headers=headers)

                jsonResult = result.json()
                if jsonResult['caughtup'] is False:
                    raise TxMismatchError

                syncedRawTxBatch = jsonResult['transactions']
                syncedRawTxs.extend(syncedRawTxBatch)
                rawLastSyncedTx = raw
                rawTxBatch = []



        for k in range(len(syncRawTxs)):
            syncRawTx = syncRawTxs[k]
            transaction = unsyncedTxs[k]
            localID = int(syncRawTx['localID'])

            assert localID == transaction.localID
            transaction.fillSyncInfo(
                syncID=localID, syncHash=syncRawTx['syncHash'],
                syncStamp=int(syncRawTx['syncStamp']),
            )

            self.syncLocalTransaction(transaction)

        return jsonResult

    def syncLocalTransaction(self, tx):
        assert isinstance(tx, Transaction)
        assert tx.localID is not None
        assert tx.syncInfoFilled()

        self.cursor.execute("""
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

        self.cursor.execute("""
            UPDATE transactions
            SET syncID = ?, syncHash = ?, syncStamp=?
            WHERE
                localID = ? AND slotHash = ? AND
                operation = ? AND origin = ? AND data = ?
            LIMIT 1
       """, (
            tx.syncID, tx.syncHash, tx.syncStamp,
            tx.localID, tx.slotHash, tx.operation,
            tx.origin, tx.rawdata
        ))

        self.database.commit()

    def getFirstUnsyncedTx(self):
        assert self.username is not None
        assert self.server is not None

        self.cursor.execute("""
            SELECT
                origin, slotHash, operation, data
            FROM transactions WHERE (
                syncHash IS NULL AND
                username = ? AND server = ?
            ) ORDER BY ID LIMIT 1
        """, (self.username, self.server))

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

    def readDatabase(self, databaseFile=None):
        startTime = time.time()
        self.loadingFile = False
        self.openDatabase(databaseFile)
        self.loadCredentials()

        self.cursor.execute("""
            SELECT 
            ID, epochDays, status, comment,
            syncID, syncHash, syncStamp
            FROM days ORDER BY epochDays
        """)

        rawDays = self.cursor.fetchall()
        rawSlotMapping = self.readRawSlots()
        # print("RAWDAYS", rawDays)
        self.mapping = {}
        days = []

        for rawDay in rawDays:
            ID, epochDays, status, comment, sID, sHash, sstamp = rawDay

            # print("RAWDAY", rawDay)
            if status in ('0', '1'):
                status = {'0': False, '1': True}[status]

            # print(f"EDAYS {[epochDays]}")
            rawDate = Datetime.fromtimestamp(epochDays * 24 * 3600)
            dateString = self.stringFromDate(rawDate)
            rawSlots = self.cursor.fetchall()

            day = TimeDay.Day(
                ID=ID, fake=False, editable=True,
                date=dateString, reasons=comment, valid=status,
                debt=None, syncID=sID, syncHash=sHash,
                syncStamp=sstamp
            )

            rawSlots = []
            if epochDays in rawSlotMapping:
                rawSlots = rawSlotMapping[epochDays]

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

            self.mapping[day.date] = day
            days.append(day)

        days = self.patchDays(days, editable=True)
        # days = self.fillDebt(days)
        self.days = days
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

    def slotEdit(self, slot, commit=True, desync=True):
        assert isinstance(slot, TimeSlot)
        assert slot.ordering > 128
        slot.desync(desync=desync)
        
        operation = QTYPES.EDIT_SLOT
        slotHash = slot.getHash(operation)
        cursor = self.database.cursor()
        slotStamp = self.stampMake()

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
            slot.surplus, slot.ordering, slotStamp,
            slot.syncID, slot.syncHash, slot.syncStamp,
            slot.ID
        ))

        self._slotTransact(
            slot=slot, operation=operation,
            updateStamp=slotStamp, slotHash=slotHash,
            cursor=cursor, commit=False
        )

        if commit:
            self.database.commit()

    def _dayMake(
        self, day, ignoreFake=False, commit=True,
        desync=True
    ):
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
                comment, dayHash
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            ID, epochDays, stamp, updateStamp, dayStatus,
            reasons, dayHash
        ))

        self.cursor.execute("""
            INSERT INTO transactions (
                localID, stamp, slotHash, operation, origin, data
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            ID, updateStamp, dayHash, operation,
            conf["ID"], day.encode()
        ))

        day.unfake()
        if commit:
            self.database.commit()

        self.dayLastID += 1
        return day

    def dayEdit(
        self, day, commit=True, ignoreFake=False,
        desync=True
    ):
        day.desync(desync=desync)

        if day.getIsFake():
            self._dayMake(
                day, ignoreFake=ignoreFake,
                commit=commit, desync=desync
            )

            return day

        assert not day.getIsFake() and day.ID is not None
        updateStamp = self.stampMake()
        operation = QTYPES.DAY_EDIT

        dayHash = day.getHash(operation)
        reasons = day.getReasons()
        epochDays = day.getEpochDays()
        dayStatus = day.getRawValid()
        ID = day.getID()

        self.cursor.execute("""
            UPDATE days SET
                epochDays = ?, updateStamp = ?, status = ?,
                comment = ?, dayHash = ?, syncID = ?,
                syncHash = ?, syncStamp = ?
            WHERE ID = ?
        """, (
            epochDays, updateStamp, dayStatus, reasons,
            dayHash, ID, day.syncID, day.syncHash, day.syncStamp
        ))

        self.cursor.execute("""
            INSERT INTO transactions (
                localID, stamp, slotHash, operation, origin, data
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            ID, updateStamp, dayHash, operation,
            conf["ID"], day.encode()
        ))

        if commit:
            self.database.commit()

        return day

    def _slotTransact(
        self, slot, operation, updateStamp,
        slotHash=None, cursor=None, commit=False
    ):
        if slotHash is None:
            slotHash = slot.getHash(operation)
        if cursor is None:
            cursor = self.cursor

        assert slotHash == slot.getHash(operation)

        cursor.execute("""
           INSERT INTO transactions (
               localID, stamp, slotHash, operation, origin, data
           ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            slot.ID, updateStamp, slotHash, operation,
            conf["ID"], slot.encode()
        ))

        if commit is True:
            self.database.commit()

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

    def slotMake(self, slot, commit=True, desync=True):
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
                surplus, saved, ordering, updateStamp, slotHash
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            slot.ID, slot.epochDays, slot.stamp, conf["ID"],
            slot.name, slot.getDuration(seconds=True), slot.surplus,
            saved, slot.ordering, updateStamp, slotHash
        ))

        self._slotTransact(
            slot=slot, operation=operation,
            updateStamp=updateStamp, slotHash=slotHash,
            cursor=cursor, commit=False
        )

        if commit is True:
            self.database.commit()

        self.slotLastID += 1
        return slot

    def slotEditOrMake(self, slot, *args, **kwargs):
        if slot.saved:
            self.slotEdit(slot, *args, **kwargs)
        else:
            slot.save()
            self.slotMake(slot, *args, **kwargs)

    def slotDelete(self, slot, commit=True, desync=True):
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
            updateStamp=stamp, slotHash=slotHash
        )

        if commit:
            self.database.commit()

    def slotSwapOrder(
        self, oldSlot, newSlot, commit=True, desync=True
    ):
        oldSlot.desync(desync=desync)
        newSlot.desync(desync=desync)

        stamp = self.stampMake()
        prevOrdering = oldSlot.ordering
        ordering = newSlot.ordering
        operation = QTYPES.SWAP_SLOTS
        # print("SWAPPY", prevOrdering, ordering)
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

        encoding, swapHash = newSlot.getSwapHash(
            newSlot, oldSlot, operation
        )

        cursor.executemany("""
            UPDATE timeslots 
            SET 
                slotHash = ?, updateStamp = ?,
                syncID = ?, syncHash = ?, syncStamp = ?
            WHERE ID = ?
        """, ((
                oldSlot.ID, swapHash, oldSlot.syncID,
                oldSlot.syncHash, oldSlot.syncStamp, stamp
            ), (
                newSlot.ID, swapHash, newSlot.syncID,
                newSlot.syncHash, newSlot.syncStamp, stamp + 1
            ))
        )

        ID = conf["ID"]
        cursor.executemany("""
            INSERT INTO transactions (
                localID, stamp, slotHash, operation, origin, data
            ) VALUES (?, ?, ?, ?, ?, ?)
        """, (
            (oldSlot.ID, stamp, swapHash, operation, ID, encoding),
            (newSlot.ID, stamp + 1, swapHash, operation, ID, encoding)
        ))

        if commit:
            self.database.commit()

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
    #days = hist.read()
    #for day in days:
    #    print(day['slots'],day['half-slots'])
