from Transaction import Transaction
from Accumulator import Accumulator
from collections import deque

import cProfile
import datetime
import sqlite3
import time
import json

import ServerDatabase
import Requester
import CmdTypes
import TxtHistory
import TimeSlot
import TimeDay
import mTypes
import traceback
import config
import sys

QTYPES = CmdTypes.CmdTypes
Datetime = datetime.datetime
TimeSlot = TimeSlot.TimeSlot
Day = TimeDay.Day


class SlotMapping(object):
    def __init__(self):
        self.id_map = {}
        self.sync_id_map = {}
        self.stamp_map = {}

    def __contains__(self, item):
        return item in self.id_map

    def add(self, newslot):
        slot_id = newslot.getID()
        stamp = int(newslot.stamp)
        assert slot_id is not None
        assert newslot.stamp is not None
        self.id_map[slot_id] = newslot

        if newslot.syncInfoFilled():
            self.sync_id_map[newslot.syncID] = slot_id

        self.stamp_map[stamp] = slot_id

    def sync_id_to_id(self, sync_id):
        return self.sync_id_map[sync_id]

    def stamp_to_id(self, stamp):
        return self.stamp_map[stamp]


class History(TxtHistory.History):
    BATCH_SIZE = 1024
    LAST_STAMP = None

    def __init__(
        self, fake_time=False, assume_id=True, conf=None,
        allow_unsafe=False
    ):
        super().__init__()
        assert type(fake_time) is bool
        conf = config.config() if conf is None else conf
        self.conf = conf

        Transaction.CURRENT_DEVICE = self.getDevice()

        self.requester = Requester.Requester(self)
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
        self.password = None
        self.access_token = None
        self.refresh_token = None
        self.passlength = 8

        self.allow_unsafe = allow_unsafe
        print(f'ALLOW-UNSAFE: {allow_unsafe}')
        self.debug = True

    def getDevice(self):
        return self.conf["ID"]

    def getServer(self):
        return self.patchAddress(self.server)

    def isAuthenticated(self):
        return self.access_token is not None

    def isDatabaseLoaded(self):
        return (
            self.lastFilename.endswith('.db') and
            self.cursor is not None
        )

    def exportDbFile(self, filename):
        startTime = time.time()
        outHist = self.__class__(fake_time=True)
        outHist.openDatabase(filename, makeTables=True)
        slotID = outHist.slotMaxID()
        turn = 0

        maxDuration = 0
        for day in self.days:
            # print(day, day.valid)
            timestamp = time.mktime(day.getDatetime().timetuple())
            epochDays = day.getEpochDays()
            # print(epochDays, day.date, day.fake)
            timePassed = 300

            day.setfake()
            outHist.dayEdit(day, ignoreFake=True, commit=False)

            for timeSlot in day.timeSlots:
                if turn % 100 == 0:
                    print(f"TURN {turn} {day.date} {day.getIsFake()}")

                slotName = timeSlot.name
                duration = timeSlot.getDuration()
                surplus = timeSlot.surplus
                slotstamp = 1000 * (timestamp + timePassed)
                maxDuration = max(timePassed, maxDuration)
                # assert timePassed < 3600 * 24

                outHist.slotRawMake(
                    epochDays, slotName, duration, surplus,
                    saved=True, parentDay=day, tieToParent=False,
                    stamp=slotstamp, ordering=slotstamp, commit=False
                )

                timePassed += duration + 60
                slotID += 1
                turn += 1

        outHist.commit()
        endTime = time.time()
        duration = endTime - startTime
        timePerSlot = duration / turn

        print("MAX DURATION", maxDuration / 3600)
        print(f"TIME TAKEN {round(duration, 2)}s")
        print(f"TIME PER SLOT {round(timePerSlot, 5)}s")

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

        result = self.requester.login()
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

    def stampMake(self, stamp=None):
        if stamp is None:
            stamp = self.stampNow()

        return stamp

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
        CREATE TABLE IF NOT EXISTS users (
            username VARCHAR(128) PRIMARY KEY DEFAULT NULL,
            priority INTEGER UNIQUE DEFAULT 1 NOT NULL
            );
            
        CREATE TABLE IF NOT EXISTS servers (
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
            
        CREATE TABLE IF NOT EXISTS timeslots (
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
            -- CHECK(saved IN ('TRUE', 'FALSE')),
            -- CHECK(deleted IN ('TRUE', 'FALSE')),
            UNIQUE (syncID, server)
            );

        CREATE TABLE IF NOT EXISTS days (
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

        CREATE TABLE IF NOT EXISTS transactions (
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            stamp INTEGER UNIQUE NOT NULL,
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
            
            UNIQUE (username, server, syncID, syncHash),
            FOREIGN KEY (server) REFERENCES servers(server),
            FOREIGN KEY (username) REFERENCES users(username),
            UNIQUE (username, server, syncStamp),
            UNIQUE (username, server, syncHash),
            UNIQUE (syncID, server)
        );
        
        CREATE TABLE IF NOT EXISTS transaction_cache (
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            rawdata JSON NOT NULL
        );
          
        CREATE TABLE IF NOT EXISTS syncs (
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
            UNIQUE (syncID, server)
        );

        CREATE TABLE IF NOT EXISTS day_sync (
            username VARCHAR(128) DEFAULT NULL,
            server VARCHAR(512) DEFAULT NULL,
            epochDays INTEGER NOT NULL,
            changeStamp INTEGER DEFAULT NULL,
            syncedChangeStamp INTEGER DEFAULT NULL,
            syncID INTEGER DEFAULT NULL,
            syncStamp INTEGER DEFAULT NULL,
            UNIQUE (username, server, epochDays)
        );

        CREATE TABLE IF NOT EXISTS day_pull (
            username VARCHAR(128) DEFAULT NULL,
            server VARCHAR(512) DEFAULT NULL,
            syncID INTEGER DEFAULT NULL,
            UNIQUE (username, server)
        );
        """)

        self._ensureSyncTables()

    def _ensureSyncTables(self):
        if self.cursor is None:
            return

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS day_sync (
            username VARCHAR(128) DEFAULT NULL,
            server VARCHAR(512) DEFAULT NULL,
            epochDays INTEGER NOT NULL,
            changeStamp INTEGER DEFAULT NULL,
            syncedChangeStamp INTEGER DEFAULT NULL,
            syncID INTEGER DEFAULT NULL,
            syncStamp INTEGER DEFAULT NULL,
            UNIQUE (username, server, epochDays)
        )
        """)

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS day_pull (
            username VARCHAR(128) DEFAULT NULL,
            server VARCHAR(512) DEFAULT NULL,
            syncID INTEGER DEFAULT NULL,
            UNIQUE (username, server)
        )
        """)

    def _syncAccount(self):
        return self.username, self.server

    def _getDaySyncRow(self, epochDays):
        self._ensureSyncTables()
        self.cursor.execute("""
            SELECT changeStamp, syncedChangeStamp, syncID, syncStamp
            FROM day_sync
            WHERE username IS ? AND server IS ? AND epochDays = ?
            LIMIT 1
        """, (self.username, self.server, int(epochDays)))

        return self.cursor.fetchone()

    def getDaySyncInfo(self, epochDays):
        row = self._getDaySyncRow(epochDays)
        if row is None:
            return {
                'changeStamp': None, 'syncedChangeStamp': None,
                'syncID': None, 'syncStamp': None
            }

        return {
            'changeStamp': row[0],
            'syncedChangeStamp': row[1],
            'syncID': row[2],
            'syncStamp': row[3]
        }

    def _setDaySyncRow(
        self, epochDays, changeStamp=None, syncedChangeStamp=None,
        syncID=None, syncStamp=None, commit=False
    ):
        self._ensureSyncTables()
        epochDays = int(epochDays)
        row = self._getDaySyncRow(epochDays)

        if row is None:
            self.cursor.execute("""
                INSERT INTO day_sync (
                    username, server, epochDays, changeStamp,
                    syncedChangeStamp, syncID, syncStamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                self.username, self.server, epochDays, changeStamp,
                syncedChangeStamp, syncID, syncStamp
            ))
        else:
            currentChange, currentSynced, currentID, currentStamp = row
            changeStamp = (
                currentChange if changeStamp is None else changeStamp
            )
            syncedChangeStamp = (
                currentSynced if syncedChangeStamp is None
                else syncedChangeStamp
            )
            syncID = currentID if syncID is None else syncID
            syncStamp = currentStamp if syncStamp is None else syncStamp

            self.cursor.execute("""
                UPDATE day_sync SET
                    changeStamp = ?, syncedChangeStamp = ?,
                    syncID = ?, syncStamp = ?
                WHERE username IS ? AND server IS ? AND epochDays = ?
            """, (
                changeStamp, syncedChangeStamp, syncID, syncStamp,
                self.username, self.server, epochDays
            ))

        if commit:
            self.commit(commit)

    def markDayChanged(
        self, epochDays, changeStamp=None, origin=None
    ):
        if epochDays is None:
            return
        if (origin is not None) and (origin != self.getDevice()):
            return

        epochDays = int(epochDays)
        changeStamp = self.stampMake(changeStamp)
        changeStamp = int(changeStamp)
        row = self._getDaySyncRow(epochDays)

        if row is None:
            self._setDaySyncRow(
                epochDays, changeStamp=changeStamp,
                syncedChangeStamp=None
            )
        elif (row[0] is None) or (int(row[0]) < changeStamp):
            self._setDaySyncRow(
                epochDays, changeStamp=changeStamp,
                syncedChangeStamp=row[1], syncID=row[2],
                syncStamp=row[3]
            )

    def getDayChangeStamp(self, dayOrEpochDays):
        if isinstance(dayOrEpochDays, Day):
            day = dayOrEpochDays
            epochDays = day.getEpochDays()
        else:
            day = None
            epochDays = int(dayOrEpochDays)

        row = self._getDaySyncRow(epochDays)
        if (row is not None) and (row[0] is not None):
            return int(row[0])

        maxStamp = 0
        self.cursor.execute("""
            SELECT MAX(updateStamp) FROM days
            WHERE epochDays = ? AND (
                (username IS ? AND server IS ?) OR
                (username IS NULL AND server IS NULL)
            )
        """, (epochDays, self.username, self.server))
        result = self.cursor.fetchone()
        if result is not None and result[0] is not None:
            maxStamp = max(maxStamp, int(result[0]))

        self.cursor.execute("""
            SELECT MAX(updateStamp) FROM timeslots
            WHERE epochDays = ? AND (
                (username IS ? AND server IS ?) OR
                (username IS NULL AND server IS NULL)
            )
        """, (epochDays, self.username, self.server))
        result = self.cursor.fetchone()
        if result is not None and result[0] is not None:
            maxStamp = max(maxStamp, int(result[0]))

        if maxStamp == 0:
            if day is None:
                try:
                    day = self.getMatchingDay(epochDays)
                except Exception:
                    day = None

            if day is not None:
                maxStamp = int(getattr(day, 'stamp', 0) or 0)

        return maxStamp

    def getDaySnapshot(self, day):
        epochDays = day.getEpochDays()
        changeStamp = self.getDayChangeStamp(day)
        syncInfo = self.getDaySyncInfo(epochDays)
        rawSlots = []

        for slot in day.timeSlots:
            if slot.deleted:
                continue

            slotData = dict(slot.toHashableDict())
            slotData.update({
                'saved': bool(slot.saved),
                'origin': slot.origin,
                'syncID': slot.syncID,
                'syncHash': slot.syncHash,
                'syncStamp': slot.syncStamp
            })
            rawSlots.append(slotData)

        rawSlots.sort(key=lambda slot: (
            slot.get('ordering', slot.get('stamp', 0)),
            slot.get('stamp', 0)
        ))

        state = {
            'date': day.date,
            'epochDays': epochDays,
            'stamp': int(getattr(day, 'stamp', changeStamp) or changeStamp),
            'reasons': day.getReasons(),
            'valid': day.getRawValid(),
            'changeStamp': int(changeStamp),
            'origin': self.getDevice(),
            'timeSlots': rawSlots
        }

        if syncInfo['syncID'] is not None:
            state['syncID'] = syncInfo['syncID']
        if syncInfo['syncStamp'] is not None:
            state['syncStamp'] = syncInfo['syncStamp']

        return state

    def getLastDaySyncID(self):
        # This tracks what has actually been pulled from the server.  It is
        # deliberately not advanced by pushes: a client that pushes a day
        # must still be able to pull older day states that it has never seen.
        self._ensureSyncTables()
        self.cursor.execute("""
            SELECT syncID FROM day_pull
            WHERE username IS ? AND server IS ?
            LIMIT 1
        """, (self.username, self.server))
        result = self.cursor.fetchone()
        if result is None or result[0] is None:
            return -1
        return int(result[0])

    def setLastDaySyncID(self, syncID, commit=False):
        self._ensureSyncTables()
        if syncID is None:
            syncID = -1
        syncID = int(syncID)

        self.cursor.execute("""
            SELECT syncID FROM day_pull
            WHERE username IS ? AND server IS ?
            LIMIT 1
        """, (self.username, self.server))
        row = self.cursor.fetchone()

        if row is None:
            self.cursor.execute("""
                INSERT INTO day_pull (username, server, syncID)
                VALUES (?, ?, ?)
            """, (self.username, self.server, syncID))
        elif (row[0] is None) or (int(row[0]) < syncID):
            self.cursor.execute("""
                UPDATE day_pull SET syncID = ?
                WHERE username IS ? AND server IS ?
            """, (syncID, self.username, self.server))

        if commit:
            self.commit(commit)

    def getPendingDayStates(self):
        states = []

        for day in self.days:
            if day.getIsFake() and (day.getID() is None):
                continue

            epochDays = day.getEpochDays()
            state = self.getDaySnapshot(day)
            row = self._getDaySyncRow(epochDays)

            if row is None:
                pending = True
            else:
                syncedStamp = row[1]
                syncID = row[2]
                pending = (
                    (syncID is None) or
                    (syncedStamp is None) or
                    (int(state['changeStamp']) > int(syncedStamp))
                )

            if pending:
                states.append(state)

        return states

    def _daySnapshotMatches(self, day, state):
        if day.getReasons() != state.get('reasons', ''):
            return False
        if day.getRawValid() != state.get('valid', day.DEFAULT_DAY_STATUS):
            return False

        def slotFields(slot):
            return (
                slot.get('name'), int(slot.get('duration', 0)),
                int(slot.get('surplus', 0)),
                int(slot.get('epochDays', 0)),
                int(slot.get('stamp', 0)),
                int(slot.get('ordering', 0)),
                bool(slot.get('deleted', False))
            )

        localSlots = [
            slotFields({
                'name': slot.name, 'duration': slot.getDuration(),
                'surplus': slot.surplus, 'epochDays': slot.epochDays,
                'stamp': slot.stamp, 'ordering': slot.ordering,
                'deleted': slot.deleted
            })
            for slot in day.timeSlots if not slot.deleted
        ]
        remoteSlots = [
            slotFields(slot) for slot in state.get('timeSlots', [])
            if not slot.get('deleted', False)
        ]

        localSlots.sort()
        remoteSlots.sort()
        return localSlots == remoteSlots

    def _applyDaySnapshot(self, state, commit=False):
        epochDays = int(state.get('epochDays', 0))
        if epochDays == 0:
            epochDays = Day.toEpochDays(state['date'])

        datestr = state.get('date', None)
        if datestr is None:
            datestr = Day.toDatestring(epochDays)

        changeStamp = state.get('changeStamp', state.get('stamp', None))
        if changeStamp is None:
            changeStamp = self.stampMake()
        changeStamp = int(changeStamp)

        try:
            day = self.mapping[datestr]
        except KeyError:
            stamp = state.get('stamp', changeStamp)
            day = Day(
                asEpochDays=True, date=epochDays,
                reasons=state.get('reasons', ''),
                valid=state.get('valid', Day.DEFAULT_DAY_STATUS),
                stamp=int(stamp), fake=True, editable=True,
                ID=None
            )

            self.insertOrUpdateDay(
                day, commit=False, desync=False,
                dayEdit=False, ignoreLocal=True
            )
            day = self.mapping[datestr]

        day.setReasons(state.get('reasons', ''))
        day.setValid(state.get('valid', day.DEFAULT_DAY_STATUS))
        if state.get('stamp') is not None:
            day.stamp = int(state['stamp'])

        if day.getID() is None:
            day.setID(self.makeDayID())
        if day.fake:
            day.unfake()

        day._syncID = state.get('syncID')
        day._syncHash = state.get('syncHash')
        day._syncStamp = state.get('syncStamp')

        cursor = self.cursor
        cursor.execute("""
            SELECT ID, stamp, updateStamp FROM days
            WHERE epochDays = ? AND (
                (username IS ? AND server IS ?) OR
                (username IS NULL AND server IS NULL)
            ) LIMIT 1
        """, (epochDays, self.username, self.server))
        existingDay = cursor.fetchone()

        if existingDay is not None:
            day.ID = int(existingDay[0])

        cursor.execute("""
            SELECT ID FROM days WHERE stamp = ? AND ID != ? LIMIT 1
        """, (day.stamp, day.getID() or -1))
        if cursor.fetchone() is not None:
            day.stamp = self.stampMake()

        updateStamp = self.stampMake()
        dayHash = day.getHash(QTYPES.DAY_EDIT)
        origin = state.get('origin', None) or self.device
        reasons = day.getReasons()
        dayStatus = day.getRawValid()

        if existingDay is None:
            cursor.execute("""
                INSERT INTO days (
                    ID, epochDays, stamp, updateStamp, origin,
                    status, comment, dayHash, username, server,
                    syncID, syncHash, syncStamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                day.getID(), epochDays, day.stamp, updateStamp,
                origin, dayStatus, reasons, dayHash,
                self.username, self.server, day.syncID,
                day.syncHash, day.syncStamp
            ))
        else:
            cursor.execute("""
                UPDATE days SET
                    stamp = ?, updateStamp = ?, origin = ?,
                    status = ?, comment = ?, dayHash = ?,
                    username = ?, server = ?, syncID = ?,
                    syncHash = ?, syncStamp = ?
                WHERE ID = ?
            """, (
                day.stamp, updateStamp, origin, dayStatus, reasons,
                dayHash, self.username, self.server, day.syncID,
                day.syncHash, day.syncStamp, day.getID()
            ))

        for oldSlot in list(day.timeSlots):
            day.onSlotOrderUpdate(None, oldSlot.ordering, oldSlot)
            day.onSlotStampUpdate(None, oldSlot.stamp, oldSlot)

        day.timeSlots.clear()
        cursor.execute("""
            DELETE FROM timeslots WHERE epochDays = ? AND (
                (username IS ? AND server IS ?) OR
                (username IS NULL AND server IS NULL)
            )
        """, (epochDays, self.username, self.server))

        rawSlots = sorted(
            state.get('timeSlots', []),
            key=lambda slot: (
                slot.get('ordering', slot.get('stamp', 0)),
                slot.get('stamp', 0)
            )
        )

        for rawSlot in rawSlots:
            if rawSlot.get('deleted', False):
                continue

            name = rawSlot.get('name', rawSlot.get('title', ''))
            if name is None or len(name) == 0:
                continue

            duration = int(rawSlot.get('duration', 0))
            surplus = int(rawSlot.get('surplus', 0))
            stamp = rawSlot.get('stamp', rawSlot.get('ordering', None))
            ordering = rawSlot.get('ordering', stamp)
            if stamp is None:
                stamp = self.stampMake()
            if ordering is None:
                ordering = stamp
            stamp, ordering = int(stamp), int(ordering)

            if self.days.hasStamp(stamp):
                stamp = self.stampMake()
            if self.days.hasOrdering(ordering):
                ordering = self.stampMake()

            slotID = self.makeSlotID(cursor=cursor)
            # the whole snapshot belongs to the client that most recently
            # changed this day; attribute its slots to that client too so
            # they are not mistaken for unsynced local slots on another
            # device that happened to create an earlier version of them
            slotOrigin = state.get('origin', None)
            if slotOrigin is None:
                slotOrigin = rawSlot.get('origin', None)

            slot = TimeSlot(
                parentDay=day, name=name, duration=duration,
                surplus=surplus, epochDays=epochDays, ID=slotID,
                ordering=ordering, stamp=stamp,
                tieToParent=False, saved=rawSlot.get('saved', True),
                deleted=False, syncID=rawSlot.get('syncID', None),
                syncHash=rawSlot.get('syncHash', None),
                syncStamp=rawSlot.get('syncStamp', None),
                origin=slotOrigin
            )

            slotHash = rawSlot.get('slotHash', None)
            if slotHash is None:
                slotHash = slot.getHash(QTYPES.MAKE_SLOT)

            day.slotAdd(slot, trigger=False, reorder=False)

            cursor.execute("""
                INSERT INTO timeslots (
                    ID, epochDays, stamp, origin, title, duration,
                    surplus, saved, ordering, updateStamp, slotHash,
                    syncID, syncHash, syncStamp, username, server
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )
            """, (
                slot.getID(), epochDays, slot.stamp, origin,
                slot.name, slot.getDuration(seconds=True),
                slot.surplus, 'TRUE' if slot.saved else 'FALSE',
                slot.ordering, self.stampMake(), slotHash,
                slot.syncID, slot.syncHash, slot.syncStamp,
                self.username, self.server
            ))

        self._setDaySyncRow(
            epochDays, changeStamp=changeStamp,
            syncedChangeStamp=changeStamp,
            syncID=state.get('syncID', None),
            syncStamp=state.get('syncStamp', None)
        )

        day.resetAllCarries()
        self.commit(commit)
        return day

    def pushDayStates(self, commit=True):
        if not self.isAuthenticated():
            return False, []
        if not hasattr(self.requester, 'pushDayStates'):
            return False, []

        states = self.getPendingDayStates()
        if len(states) == 0:
            return False, []

        jsonResult = self.requester.pushDayStates(
            states, self.getLastDaySyncID(),
            server=self.getServer()
        )

        if 'days' not in jsonResult:
            jsonResult['days'] = jsonResult.get('day_states', [])

        canonical = jsonResult.get('days', [])
        rerender = False

        for state in canonical:
            epochDays = int(state.get('epochDays', 0))
            if epochDays == 0:
                epochDays = Day.toEpochDays(state['date'])

            serverStamp = state.get('changeStamp', state.get('stamp', 0))
            serverStamp = int(serverStamp or 0)
            localStamp = self.getDayChangeStamp(epochDays)
            info = self.getDaySyncInfo(epochDays)
            oldSynced = info.get('syncedChangeStamp', None)
            current = self.getMatchingDay(epochDays)

            if serverStamp >= localStamp:
                if (current is None) or (
                    not self._daySnapshotMatches(current, state)
                ):
                    self._applyDaySnapshot(state, commit=False)
                    rerender = True

                self._setDaySyncRow(
                    epochDays, changeStamp=serverStamp,
                    syncedChangeStamp=serverStamp,
                    syncID=state.get('syncID', None),
                    syncStamp=state.get('syncStamp', None)
                )
            else:
                # local has an even newer change; keep it pending and let
                # the next push make it authoritative
                self._setDaySyncRow(
                    epochDays, changeStamp=localStamp,
                    syncedChangeStamp=oldSynced,
                    syncID=state.get('syncID', None),
                    syncStamp=state.get('syncStamp', None)
                )

        self.commit(commit)
        return rerender, canonical

    def pullDayStates(self, commit=True, ignoreLocal=False):
        if not self.isAuthenticated():
            return False, []
        if not hasattr(self.requester, 'pullDayStates'):
            return False, []

        lastDaySyncID = self.getLastDaySyncID()
        allStates = []
        rerender = False
        turn = 0

        while True:
            turn += 1
            jsonResult = self.requester.pullDayStates(
                lastDaySyncID, server=self.getServer()
            )

            states = jsonResult.get('days', None)
            if states is None:
                states = jsonResult.get('day_states', [])
            done = jsonResult.get('done', True)

            if len(states) == 0:
                break

            for state in states:
                allStates.append(state)
                epochDays = int(state.get('epochDays', 0))
                if epochDays == 0:
                    epochDays = Day.toEpochDays(state['date'])

                serverStamp = state.get('changeStamp', state.get('stamp', 0))
                serverStamp = int(serverStamp or 0)
                localStamp = self.getDayChangeStamp(epochDays)
                info = self.getDaySyncInfo(epochDays)
                oldSynced = info.get('syncedChangeStamp', None)
                current = self.getMatchingDay(epochDays)
                stateID = state.get('syncID', None)

                if (
                    (not ignoreLocal) and (current is not None) and
                    (localStamp > serverStamp)
                ):
                    # do not clobber a newer local edit; it will be pushed
                    # on the next sync pass
                    self._setDaySyncRow(
                        epochDays, changeStamp=localStamp,
                        syncedChangeStamp=oldSynced,
                        syncID=stateID,
                        syncStamp=state.get('syncStamp', None)
                    )
                else:
                    if (current is None) or (
                        not self._daySnapshotMatches(current, state)
                    ):
                        self._applyDaySnapshot(state, commit=False)
                        rerender = True

                    self._setDaySyncRow(
                        epochDays, changeStamp=serverStamp,
                        syncedChangeStamp=serverStamp,
                        syncID=stateID,
                        syncStamp=state.get('syncStamp', None)
                    )

                if stateID is not None:
                    lastDaySyncID = max(lastDaySyncID, int(stateID))

            if done:
                break
            if turn > 10000:
                break

        self.setLastDaySyncID(lastDaySyncID, commit=False)
        self.commit(commit)
        return rerender, allStates

    def pushDays(self, *args, **kwargs):
        return self.pushDayStates(*args, **kwargs)

    def pullDays(self, *args, **kwargs):
        return self.pullDayStates(*args, **kwargs)

    def getDayStates(self, *args, **kwargs):
        return self.pullDayStates(*args, **kwargs)

    def _collectSlots(self):
        slots = []

        while True:
            row = self.cursor.fetchone()
            if row is None:
                break

            (ID, epochDays, stamp, title, duration,
                surplus, ordering, deleted, slotHash,
                syncID, syncHash, syncStamp
            ) = row

            assert deleted in ('TRUE', 'FALSE')
            deleted = {'TRUE': True, 'FALSE': False}[deleted]

            slot = TimeSlot(
                parentDay=None, name=title, duration=duration,
                surplus=surplus, ID=ID, ordering=ordering,
                tieToParent=False, stamp=stamp, deleted=deleted,
                epochDays=epochDays, slotHash=slotHash,
                syncID=syncID, syncHash=syncHash, syncStamp=syncStamp
            )

            try:
                assert not slot.syncInfoFilled()
            except AssertionError as e:
                print(f'SLOT WITHOUT TX IS ALR SYNCED {slot}')
                if not self.allow_unsafe:
                    raise e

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
            slotHash AS slotHash,
            
            syncID AS syncID,
            syncHash AS syncHash,
            syncStamp AS syncStamp
        FROM timeslots
        WHERE localID NOT IN (
            SELECT localID FROM transactions
        ) AND timeslots.origin = ?
        """, (
            self.getDevice(),
        ))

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
            NULL,
            
            timeslots.syncID AS syncID,
            timeslots.syncHash AS syncHash,
            timeslots.syncStamp AS syncStamp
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
        ) WHERE timeslots.origin = ?
        """, (
            self.getDevice(),
        ))

        return self._collectSlots()

    def getOrderingBefore(self, ordering):
        self.cursor.execute("""
            SELECT ordering
            FROM timeslots WHERE (
                (username = ? AND server = ?) OR
                (username IS NULL AND server IS NULL)
            ) AND ordering < ?
            ORDER BY ordering DESC LIMIT 1
        """, (
            self.username, self.server, ordering
        ))

        row = self.cursor.fetchone()
        if row is None:
            return None

        return row[0]

    def getOrderingAfter(self, ordering):
        self.cursor.execute("""
           SELECT ordering
           FROM timeslots WHERE (
               (username = ? AND server = ?) OR
               (username IS NULL AND server IS NULL)
           ) AND ordering > ?
           ORDER BY ordering DESC LIMIT 1
       """, (
            self.username, self.server, ordering
        ))

        row = self.cursor.fetchone()
        if row is None:
            return None

        return row[0]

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

    def __enter__(self):
        assert self.allowCommits
        self.ban()

    def __exit__(self, type, value, traceback):
        assert not self.allowCommits
        self.unban()

    def coverTransactions(self):
        # create txs for slots without txs
        self.patchCachedLocalTxs()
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
        print('OPEN DB FILE', databaseFile)
        self.loadType = 'database'

        if databaseFile is None:
            if self.databaseFile is None:
                databaseFile = 'history.db'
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
        else:
            self._ensureSyncTables()

    def serverTokenRefresh(self, commit=True):
        assert self.username is not None
        assert self.server is not None
        assert self.refresh_token is not None

        result = self.requester.refresh()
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

        self.commit(commit)
        self.lastTokenRefresh = time.perf_counter()
        return json_result, True

    def hasLocalTxs(self):
        self.cursor.execute("""
            SELECT COUNT(*)
            FROM transactions WHERE (
                syncHash IS NULL AND (
                    (username = ? AND server = ?) OR
                    (username IS NULL AND server IS NULL)
                )
            ) ORDER BY ID
        """, (self.username, self.server))

        localTxs = int(self.cursor.fetchone()[0])
        return localTxs > 0

    def getLocalTxs(self):
        self.cursor.execute("""
           SELECT 
               ID, localID, origin, slotHash,
               operation, data, stamp
           FROM transactions WHERE ((
                syncStamp IS NULL OR
                syncHash IS NULL OR
                syncID IS NULL
           ) AND (
               (username = ? AND server = ?) OR
               (username IS NULL AND server IS NULL)
           )) ORDER BY ID DESC
        """, (self.username, self.server))

        transactions = []

        while True:
            row = self.cursor.fetchone()
            if row is None:
                break

            (ID, localID, origin, slotHash,
                operation, rawdata, stamp
            ) = row

            transactions.append(Transaction(
                origin=origin, slotHash=slotHash,
                operation=operation, rawdata=rawdata,
                localID=localID, ID=ID, stamp=stamp
            ))

        return transactions

    def getPreviousTx(self, tx):
        self.cursor.execute("""
            SELECT 
               ID, localID, origin, slotHash,
               operation, data, stamp
            FROM transactions WHERE (
                ID != ? AND localID = ? AND 
                txItem = ? AND (
                   (username = ? AND server = ?) OR
                   (username IS NULL AND server IS NULL)
                )
            ) ORDER BY ID DESC LIMIT 1
        """, (
            tx.ID, tx.localID, tx.getItemType(),
            self.username, self.server
        ))

        row = self.cursor.fetchone()
        if row is None:
            return row

        (ID, localID, origin, slotHash,
            operation, rawdata, stamp
        ) = row

        return Transaction(
            origin=origin, slotHash=slotHash,
            operation=operation, rawdata=rawdata,
            localID=localID, ID=ID, stamp=stamp
        )

    def _purgeLocalTxs(self, commit=True):
        self.cursor.execute("""
        DELETE FROM transactions WHERE ((
            (username = ? AND server = ?) OR
            (username IS NULL AND server IS NULL)
         )) AND (
            syncStamp IS NULL OR syncHash IS NULL OR
            syncID IS NULL
         ) ORDER BY ID DESC LIMIT 1
      """, (self.username, self.server))

        self.commit(commit)

    def _purgeAll(self, commit=True):
        self.cursor.execute("DELETE FROM transaction_cache")
        self.cursor.execute("DELETE FROM transactions")
        self.cursor.execute("DELETE FROM timeslots")
        self.cursor.execute("DELETE FROM days")
        self._ensureSyncTables()
        self.cursor.execute("DELETE FROM day_sync")
        self.cursor.execute("DELETE FROM day_pull")

        self.commit(commit)
        self.slotLastID = 0
        self.dayLastID = 0

    def _undoTransact(self, tx, commit=True):
        assert not tx.syncInfoFilled()
        assert tx.stamp is not None
        assert tx.localID is not None
        itemType = tx.getItemType()
        previousTx = self.getPreviousTx(tx)

        if itemType == QTYPES.DAY:
            day = Day(**tx.txdata)
            matchingDay = self[day.date]
            matchingDay.setID(tx.localID, check=False)

            if previousTx is None:
                matchingDay.reset()
                self._dayDestroy(matchingDay)
            else:
                prevDay = Day(**previousTx.txdata)
                matchingDay.match(prevDay)
                prevDay.setID(previousTx.localID)

                self._dayTransact(
                    prevDay, operation=previousTx.operation,
                    updateStamp=tx.stamp, commit=False,
                    dayUpdate=True, appendTx=False
                )

        elif itemType == QTYPES.TIMESLOT:
            slot, pslot = tx.makeItem(), None
            day = self.getMatchingDay(slot.epochDays)

            if previousTx is not None:
                pslot = TimeSlot(**previousTx.txdata)
                pslot.setID(tx.localID)

            if tx.operation == QTYPES.MAKE_SLOT:
                try:
                    assert previousTx is None
                except AssertionError as e:
                    print(f'TX {tx} PREVTX {previousTx} SLOT {slot}')
                    raise e

                day.slotTransact(slot, QTYPES.DELETE_SLOT, check=False)
                self._slotDestroy(slot)
            elif tx.operation == QTYPES.DELETE_SLOT:
                day.slotTransact(pslot, QTYPES.MAKE_SLOT)
                self._slotUndelete(pslot, updateStamp=previousTx.stamp)
            elif tx.operation == QTYPES.EDIT_SLOT:
                day.slotTransact(pslot, QTYPES.EDIT_SLOT)
                self._slotTransact(
                    pslot, operation=QTYPES.EDIT_SLOT,
                    updateStamp=previousTx.stamp, commit=False,
                    slotUpdate=True, appendTx=False, enforce=False
                )
            else:
                print(f'TX FAIL {tx} {tx.operation} {previousTx}')
                raise NotImplementedError
        else:
            raise NotImplementedError

        self.commit(commit)

    def _cacheLocalTx(self, localTx):
        assert not localTx.syncInfoFilled()
        assert localTx.ID is not None
        rawLocalTx = localTx.toExtraDict()
        strLocalTx = str(rawLocalTx)

        try:
            self.cursor.execute("""
                INSERT INTO transaction_cache(rawdata)
                VALUES (?)
            """, (strLocalTx,))
        except sqlite3.InterfaceError as e:
            print(f'CACHE ERROR {localTx} {rawLocalTx}')
            raise e

        self.cursor.execute("""
            DELETE FROM transactions WHERE ID = ?
        """, (localTx.ID,))

    def _fetchLocalCache(self):
        self.cursor.execute("""
            SELECT ID, rawdata FROM transaction_cache
            ORDER BY ID
        """)

        self.cursor.execute("DELETE FROM transaction_cache")
        rawLocalTxs = self.cursor.fetchall()
        localTxs = []

        for ID, rawdata in rawLocalTxs:
            if type(rawdata) is bytes:
                rawdata = rawdata.decode('utf-8')

            try:
                txdata = json.loads(rawdata)
            except json.decoder.JSONDecodeError as e:
                print(f'PARSE FAIL {rawdata} {type(rawdata)}')
                raise e

            localTx = Transaction(**txdata)
            localTxs.append(localTx)

        self.commit()
        return localTxs

    def cutLocalTxs(self):
        self.ban()
        localTxs = self.getLocalTxs()
        for localTx in localTxs:
            #print('LOCALTX', localTx)
            self._undoTransact(localTx, commit=False)
            self._cacheLocalTx(localTx)

        self._purgeLocalTxs(commit=False)

        self.unban()
        self.commit()
        return localTxs

    @staticmethod
    def _optimizeLocalTxs(localTxs):
        mapping, finalTxs = {}, []
        for localTx in localTxs[::-1]:
            identifier = (localTx.operation, localTx.localID)
            if identifier in mapping:
                continue
            elif localTx.operation == QTYPES.DELETE_SLOT:
                continue

            mapping[identifier] = localTx
            finalTxs.append(localTx)

        finalTxs = finalTxs[::-1]
        return finalTxs

    def _patchLocalSlotTx(
        self, localTx, localIdMap
    ):
        itemType = localTx.getItemType()
        assert itemType == QTYPES.TIMESLOT
        assert not localTx.syncInfoFilled()
        assert localTx.stamp is not None
        assert localTx.localID is not None

        slot = TimeSlot(**localTx.txdata)
        slot.setID(localTx.localID)
        ordering = slot.ordering
        stamp = slot.stamp
        ID = slot.ID

        badLocalID = ID in localIdMap
        newTx = localTx
        changed = False

        try:
            if ID != self.days.getFromStamp(stamp).ID:
                slot.ordering = self.stampMake()
                assert not self.days.hasStamp(slot.stamp)
                changed = True
        except KeyError:
            pass

        try:
            if ID != self.days.getFromOrdering(ordering).ID:
                slot.ordering = self.stampMake()
                assert not self.days.hasOrdering(slot.ordering)
                changed = True
        except KeyError:
            pass

        if badLocalID and localIdMap[ID].stamp != stamp:
            assert localTx.operation == QTYPES.MAKE_SLOT
            slot.setID(self.makeSlotID(), check=False)
            changed = True

        if changed:
            slotHash = slot.getHash(localTx.operation)
            newTx = Transaction(
                origin=self.getDevice(),
                slotHash=slotHash, operation=localTx.operation,
                localID=slot.ID, rawdata=slot.encode(),
                ID=None, stamp=None
            )

        return newTx

    def _patchLocalDayTx(self, localTx, dayLocalIdMap):
        itemType = localTx.getItemType()
        assert itemType == QTYPES.DAY
        assert not localTx.syncInfoFilled()
        assert localTx.stamp is not None
        assert localTx.localID is not None

        newTx = localTx
        ID = localTx.localID
        day = Day(**localTx.txdata)
        day.setID(localTx.localID)
        badLocalID = ID in dayLocalIdMap

        if badLocalID and dayLocalIdMap[ID].date != day.date:
            assert localTx.operation == QTYPES.MAKE_SLOT
            day.ID = self.makeDayID()

            dayHash = day.getHash(localTx.operation)
            newTx = Transaction(
                origin=self.getDevice(), slotHash=dayHash,
                operation=localTx.operation, rawdata=day.encode(),
                localID=day.ID, ID=None, stamp=None
            )

        return newTx

    def patchCachedLocalTxs(self):
        localTxs = self._fetchLocalCache()
        if len(localTxs) == 0:
            return

        with self:
            dayLocalIdMap, localIdMap = {}, {}
            localTxs = self._optimizeLocalTxs(localTxs)
            cursor = self.database.cursor()

            for day in self.days:
                for slot in day.timeSlots:
                    if not slot.saved:
                        continue

                    try:
                        assert slot.ID is not None
                        assert slot.ordering is not None
                        assert slot.ID is not None
                    except AssertionError as e:
                        print(f'MAPPING CHECK FAIL {slot}')
                        if not self.allow_unsafe:
                            raise e

                    localIdMap[slot.ID] = slot

                if day.ID is not None:
                    dayLocalIdMap[day.ID] = day

            for tx in localTxs:
                assert not tx.syncInfoFilled()
                assert tx.stamp is not None
                assert tx.localID is not None
                itemType = tx.getItemType()

                if itemType == QTYPES.TIMESLOT:
                    tx = self._patchLocalSlotTx(tx, localIdMap)
                elif itemType == QTYPES.DAY:
                    tx = self._patchLocalDayTx(tx, dayLocalIdMap)

                self.applyTx(
                    tx, commit=False, txCursor=cursor,
                    sync=False
                )

        self.commit()

    @property
    def pullTransactions(self):
        if self.debug:
            # print('DEBUG MODE ON')
            return self.pullRemoteProfile
        else:
            # print('DEBUG MODE OFF')
            return self.pullRemoteTransactions

    @property
    def pushTransactions(self):
        if self.debug:
            # print('DEBUG MODE ON')
            return self.pushLocalProfile
        else:
            # print('DEBUG MODE OFF')
            return self.pushLocalTransactions

    def resyncAll(self):
        self._purgeAll()
        return self.pullTransactions(ignoreLocal=True)

    def serverUpdate(self):
        try:
            return self._serverUpdate()
        except Exception as e:
            self.unban()
            raise e

    def _serverUpdate(self):
        rerenderNeeded = False
        remoteSyncedCount = 0
        localSyncedCount = 0

        if not (
            hasattr(self.requester, 'pushDayStates') and
            hasattr(self.requester, 'pullDayStates')
        ):
            return self._serverUpdateLegacy()

        # Ensure we are authenticated and that the server is reachable.
        self.getLatestServerTx()

        # Push local changes first.  pushLocalTransactions also publishes a
        # full snapshot of every day that has local changes, so the server's
        # copy of those days becomes exactly what this client currently has.
        localRerender, localTxs = self.pushTransactions()
        localSyncedCount = len(localTxs)
        rerenderNeeded |= localRerender

        # Snapshot pull is authoritative.  It replaces whole days instead of
        # replaying individual remote transactions over local state.
        remoteRerender, remoteDays = self.pullDayStates()
        remoteSyncedCount = len(remoteDays)
        rerenderNeeded |= remoteRerender

        hasMixedTxs = (len(localTxs) > 0) and (len(remoteDays) > 0)
        txCount = (localSyncedCount, remoteSyncedCount)

        self.commit()
        print('SERVER UPDATE COMPLETE')
        return rerenderNeeded, hasMixedTxs, txCount

    def _serverUpdateLegacy(self):
        rerenderNeeded = False
        remoteSyncedCount = 0
        localSyncedCount = 0

        lastTxResponse = self.getLatestServerTx()
        lastServerTx = lastTxResponse['lastTx']

        if lastServerTx is None:
            localRerender, localTxs = self.pushTransactions()
            localSyncedCount = len(localTxs)
            txCount = (localSyncedCount, remoteSyncedCount)
            return localRerender, False, txCount

        lastServerTx = Transaction(**lastServerTx)
        lastSyncedTx = self.getLastSyncedTx()
        nowSyncID = -1
        newSyncID = lastServerTx.syncID
        if lastSyncedTx is not None:
            nowSyncID = lastSyncedTx.syncID

        remoteTxs = []
        if (newSyncID > nowSyncID) or lastSyncedTx is None:
            localTxs = self.cutLocalTxs()
            remoteRerender, remoteTxs = self.pullTransactions()
            remoteSyncedCount = len(remoteTxs)
            rerenderNeeded |= remoteRerender
            self.patchCachedLocalTxs()

        localRerender, localTxs = self.pushTransactions()
        localSyncedCount = len(localTxs)
        rerenderNeeded |= localRerender

        hasMixedTxs = (len(localTxs) > 0) and (len(remoteTxs) > 0)
        txCount = (localSyncedCount, remoteSyncedCount)
        return rerenderNeeded, hasMixedTxs, txCount

    def runProfile(self, func, filepath, *args, **kwargs):
        startTime = Datetime.now().timestamp()
        profiler = cProfile.Profile()
        result = profiler.runcall(func, *args, **kwargs)
        endTime = Datetime.now().timestamp()
        duration = endTime - startTime

        if duration > 5:
            profiler.dump_stats(filepath)

        return result

    def pushLocalProfile(self, *args, **kwargs):
        pusher = self.pushLocalTransactions
        stamp = int(Datetime.now().timestamp())
        filepath = f'profiles/pusher-{stamp}.record'
        return self.runProfile(pusher, filepath, *args, **kwargs)

    def pullRemoteProfile(self, *args, **kwargs):
        puller = self.pullRemoteTransactions
        stamp = int(Datetime.now().timestamp())
        filepath = f'profiles/puller-{stamp}.record'
        return self.runProfile(puller, filepath, *args, **kwargs)

    def getLastSyncedTx(self):
        self.cursor.execute("""
            SELECT 
                ID, localID, origin, slotHash,
                operation, data, syncID, syncHash,
                syncStamp, stamp
            FROM transactions WHERE 
                syncHash IS NOT NULL AND
                username = ? AND server = ?
            ORDER BY syncID DESC LIMIT 1
        """, (self.username, self.server))

        row = self.cursor.fetchone()
        if row is None:
            return None

        (ID, localID, origin, slotHash, operation,
            rawdata, syncID, syncHash, syncStamp, stamp
        ) = row

        assert type(rawdata) is str
        transaction = Transaction(
            origin=origin, slotHash=slotHash, operation=operation,
            localID=localID, rawdata=rawdata, syncID=syncID,
            syncHash=syncHash, syncStamp=syncStamp, ID=ID,
            stamp=stamp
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
                operation, data, stamp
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
                operation, rawdata, stamp
            ) = row

            # input(f'TXDATA {rawdata} {type(rawdata)}')
            try:
                transactions.append(Transaction(
                    origin=origin, slotHash=slotHash,
                    operation=operation, rawdata=rawdata,
                    localID=localID, ID=ID, stamp=stamp
                ))
            except AssertionError as e:
                print(f'TX ASSERT FAIL {rawdata} {type(rawdata)}')
                raise e

        # print('UNSYNC COLLECTED', self.cursor.rowcount, len(transactions))
        return transactions

    @property
    def reqHeader(self):
        return {'Authorization': f"Bearer {self.access_token}"}

    def pullRemoteBatch(
        self, txNow, commit=False, cursorAccum=None,
        executeBatch=False, idList=None, ignoreLocal=False
    ):
        idList = SlotMapping() if idList is None else idList
        assert isinstance(idList, SlotMapping)

        self.ban()
        server = self.getServer()
        if cursorAccum is None:
            cursor = self.database.cursor()
            cursorAccum = Accumulator(cursor)
            executeBatch = True

        needsRerender = False
        jsonResult = self.requester.pullBatch(txNow, server=server)
        transactions = jsonResult['transactions']
        done = jsonResult['done']

        if ignoreLocal:
            print('BATCH IGNORE LOCAL', ignoreLocal)

        for rawTx in transactions:
            tx = Transaction(**rawTx)
            # print('REMOTE-SYNC-TX', tx)
            item, rerender = self.syncTransaction(
                tx, commit=False, isLocalTx=False,
                txCursor=cursorAccum, idList=idList,
                ignoreLocal=ignoreLocal
            )

            needsRerender |= rerender

        finalTx = txNow
        if len(transactions) > 0:
            finalTx = transactions[-1]

        if executeBatch:
            cursorAccum.executeAll()

        self.unban()
        self.commit(commit)
        return needsRerender, transactions, finalTx, done

    def pullRemoteTransactions(self, ignoreLocal=False):
        """Pull remote changes.

        Day snapshots are the authoritative unit of synchronization.  If the
        server supports them (all current servers do), transaction replay is
        skipped for state changes because it can only merge partial edits
        instead of selecting the client with the latest day state.
        """
        try:
            probe = self.requester.pullDayStates(
                self.getLastDaySyncID(), server=self.getServer()
            )
        except Exception as e:
            print(f'DAY PULL UNSUPPORTED, FALLING BACK {e}')
            return self._pullRemoteTransactionsLegacy(
                ignoreLocal=ignoreLocal
            )

        if not isinstance(probe, dict):
            return self._pullRemoteTransactionsLegacy(
                ignoreLocal=ignoreLocal
            )
        if ('days' not in probe) and ('day_states' not in probe):
            return self._pullRemoteTransactionsLegacy(
                ignoreLocal=ignoreLocal
            )

        return self.pullDayStates(ignoreLocal=ignoreLocal)

    def _pullRemoteTransactionsLegacy(self, ignoreLocal=False):
        cursorAccum = Accumulator(self.database.cursor())
        lastSyncedTx = self.getLastSyncedTx()
        lastSyncedID, rawLastSyncedTx = -1, None

        if lastSyncedTx is not None:
            rawLastSyncedTx = lastSyncedTx.toExtraDict()
            lastSyncedID = lastSyncedTx.syncID

        needsRerender = False
        lastTxResponse = self.getLatestServerTx()
        lastServerTx = lastTxResponse['lastTx']
        assert lastServerTx is not None
        lastServerTx = Transaction(**lastServerTx)
        newSyncID = lastServerTx.syncID
        rawTransactions = []
        idList = SlotMapping()

        if ignoreLocal:
            print('REMOTE PULL IGNORE LOCAL', ignoreLocal)

        while newSyncID > lastSyncedID:
            result = self.pullRemoteBatch(
                rawLastSyncedTx, commit=False,
                cursorAccum=cursorAccum, executeBatch=False,
                idList=idList, ignoreLocal=ignoreLocal
            )

            rerender, transactions, rawTx, done = result
            rawTransactions.extend(transactions)
            needsRerender |= rerender
            rawLastSyncedTx = rawTx

            lastSyncedTx = Transaction(**rawLastSyncedTx)
            print('P-BATCH', lastSyncedID, newSyncID, lastSyncedTx)
            assert lastSyncedTx.syncInfoFilled()
            lastSyncedID = lastSyncedTx.syncID

        try:
            cursorAccum.executeAll()
        except sqlite3.IntegrityError as e:
            rows = cursorAccum.getArgsFromQuery("""
            INSERT INTO timeslots (
                ID, epochDays, stamp, origin, title, duration,
                surplus, saved, ordering, updateStamp, slotHash,
                syncID, syncHash, syncStamp, username, server
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """)

            idMap = {}
            for row in rows:
                if row[0] in idMap:
                    print('BAD ROW', row)
                    print('EXISTING', idMap[row[0]])
                    break

                idMap[row[0]] = row

            raise e

        self.commit()

        return needsRerender, rawTransactions

    def isLocallyExisting(self, tx, verifyHash=True):
        assert tx.operation is not None
        assert tx.localID is not None
        assert tx.origin is not None

        checks = [self.username, self.server, tx.localID, tx.origin]
        print(f'PLAT {checks}')

        self.cursor.execute("""
            SELECT slotHash
            FROM transactions WHERE 
                username = ? AND server = ? AND
                localID = ? AND origin = ? AND
                operation = ?
        """, (
            self.username, self.server,
            tx.localID, tx.origin, tx.operation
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
        txCursor=None, idList=None, ignoreLocal=False
    ):
        idList = SlotMapping() if idList is None else idList
        assert isinstance(idList, SlotMapping)
        assert isinstance(tx, Transaction)

        if isLocalTx is None:
            isLocalTx = self.isLocallyExisting(tx)

        try:
            if not isLocalTx:
                item, rerender = None, True
                result = self.onRemoteTxSync(
                    tx, commit=False, txCursor=txCursor,
                    idList=idList, ignoreLocal=ignoreLocal
                )

                if result is None:
                    print('LOCAL SYNC NONE')
                elif result is False:
                    print('LOCAL HAS SYNC')
                else:
                    item, rerender = result

            else:
                # print('ON LOCALEE SYNC')
                item, rerender = self.onLocalTxSync(
                    tx, commit=False, verifyLocal=False,
                    txCursor=txCursor
                )
        except AssertionError as e:
            print(f'SYNC-ASSERT-FAIL {isLocalTx} {tx}')
            raise e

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
        assert tx.origin is not None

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
            tx.origin, tx.slotHash, tx.operation, tx.rawdata,
            tx.syncHash, tx.syncStamp, tx.syncID
        ))

        if not syncTxData:
            return self.commit(commit)

        elif useID and tx.hasID():
            cursor.execute("""
                UPDATE transactions
                SET syncID = ?, syncHash = ?, syncStamp=?
                WHERE ID = ?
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
            """, (
                tx.syncID, tx.syncHash, tx.syncStamp,
                tx.localID, tx.slotHash, tx.operation,
                tx.origin, tx.rawdata
            ))

        if enforce:
            updatedRows = cursor.rowcount
            assert updatedRows > 0
            assert updatedRows <= 1

        self.commit(commit)

    def onLocalTxSync(
        self, tx, commit=False, verifyLocal=True,
        txCursor=None, enforce=True
    ):
        # print(f'L-TX {tx}')
        assert not verifyLocal or self.isLocallyExisting(tx)
        assert tx.origin == self.getDevice()
        assert isinstance(tx, Transaction)
        assert tx.localID is not None
        assert tx.syncInfoFilled()

        item = None
        op = tx.operation
        updateStamp = self.stampMake()
        dayMatched = False

        if tx.operation in tx.SLOT_TXS:
            item = newslot = tx.makeItem()
            assert newslot.syncInfoFilled()
            # print('SLOTSET', tx.localID, newslot)

            day = self.getMatchingDay(newslot.epochDays)
            transacted, slot = day.slotTransact(newslot, op)
            self._slotTransact(
                commit=False, appendTx=False,
                slot=newslot, operation=tx.operation,
                updateStamp=updateStamp, enforce=enforce,
                slotUpdate=True, syncVerify=True,
                showTraceback=False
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

    def applyTx(
        self, tx, commit=False, txCursor=None,
        sync=None, idList=None, ignoreLocal=False
    ):
        idList = SlotMapping() if idList is None else idList
        assert isinstance(idList, SlotMapping)
        dayMatched = False

        if sync is None:
            sync = tx.syncInfoFilled()

        item = tx.makeItem(enforce=sync)

        if tx.operation in tx.SLOT_TXS:
            newslot = item
            day = self.getMatchingDay(newslot.epochDays)

            if tx.origin == self.getDevice():
                if not ignoreLocal:
                    assert newslot.ID is not None
                elif newslot.ID is None:
                    newslot.setID(self.makeSlotID())

            elif tx.operation == QTYPES.MAKE_SLOT:
                newslot.setID(self.makeSlotID(), check=False)
            else:
                slotID, slot = None, None

                try:
                    assert newslot.stamp is not None
                    assert type(newslot.stamp) == int
                except AssertionError as e:
                    print('BAD NEWSTAMP', newslot, newslot.stamp)
                    raise e

                try:
                    slot = self.days.getSlotByStamp(newslot.stamp)
                    slotID = slot.ID
                except KeyError as e:
                    if ignoreLocal:
                        assert newslot.syncInfoFilled()
                        slotID = idList.stamp_to_id(newslot.stamp)
                    else:
                        raise e
                try:
                    assert slotID is not None
                    newslot.setID(slotID, check=False)
                except AssertionError as e:
                    if not ignoreLocal:
                        raise e
                    if slot is not None and slotID is None:
                        slot.setID(self.makeSlotID())
                        newslot.setID(slot.getID())

            if tx.operation == QTYPES.MAKE_SLOT:
                while newslot.ID in idList:
                    print('WARNING: ID COLLISION', newslot)
                    newslot.setID(self.makeSlotID(), check=False)
                    print('NEW SLOT-ID', newslot)

                assert newslot.ID not in idList
                idList.add(newslot)

            if day is not None:
                # print('TRASLOT', newslot, tx)
                if not ignoreLocal:
                    day.slotTransact(newslot, tx.operation)
            else:
                # print('DAY EMPTY', day)
                pass

            if tx.operation == QTYPES.MAKE_SLOT:
                slotTxExecute = self.slotMake
            elif tx.operation == QTYPES.EDIT_SLOT:
                slotTxExecute = self.slotEdit
            elif tx.operation == QTYPES.DELETE_SLOT:
                slotTxExecute = self.slotDelete
            else:
                raise TypeError

            args, kwargs = mTypes.kwargify(
                newslot, commit=False, desync=False,
                origin=tx.origin, syncVerify=sync,
                enforce=False, cursor=txCursor
            )

            try:
                slotTxExecute(*args, **kwargs)
            except AssertionError as e:
                print(f'ASSERT TX FAIL {newslot} {e} {tx}')
                raise e
            except sqlite3.IntegrityError as e:
                if self.syncedSlotExists(newslot):
                    return item, dayMatched

                # timeslot with ID already exists
                print(f'APPLY TX FAIL {newslot} {e} {tx}')
                if not self.allow_unsafe:
                    assert tx.operation == QTYPES.MAKE_SLOT
                    raise e

                # shift synced tx ID of conflicting slot
                newID = self.makeSlotID()
                self._shiftSlotID(newslot.ID, newID, commit=False)
                slotTxExecute(*args, **kwargs)

        elif tx.operation == QTYPES.DAY_EDIT:
            day = item

            try:
                dayMatched |= self.insertOrUpdateDay(
                    day, commit=False, desync=False, origin=tx.origin,
                    syncVerify=sync, dayEdit=True,
                    ignoreLocal=ignoreLocal
                )
            except sqlite3.IntegrityError as e:
                print('DAY SQLITE ERROR', day)
                if not ignoreLocal:
                    raise e

        else:
            raise TypeError(f'UNKNOWN OPERATION {tx.operation}')

        if sync:
            self.setTxSync(
                tx, commit=False, cursor=txCursor,
                syncTxData=False
            )

        self.commit(commit)
        return item, dayMatched

    def onRemoteTxSync(
        self, tx, commit=False, txCursor=None, idList=None,
        ignoreLocal=False
    ):
        idList = SlotMapping() if idList is None else idList
        assert isinstance(idList, SlotMapping)
        assert self.username is not None
        assert self.server is not None
        origin = self.getDevice()

        try:
            if not self.allow_unsafe and (tx.origin == origin):
                itemType = tx.getItemType()
                item = tx.makeItem()

                epochDays = item.epochDays
                dayObj = None

                try:
                    dayObj = self.findByEpochDays(epochDays)
                except KeyError as e:
                    if not ignoreLocal:
                        raise TxMismatchError

                # print('DAYOBJ', self.allow_unsafe, dayObj, epochDays)
                assert ignoreLocal or dayObj is not None

                if itemType == QTYPES.TIMESLOT:
                    if not ignoreLocal:
                        slot = dayObj.slotFind(item)
                        if slot is None:
                            raise TxMismatchError

                    # assert slot.syncInfoFilled()
                elif itemType == QTYPES.DAY:
                    # assert ignoreLocal or dayObj.syncInfoFilled()
                    pass
                else:
                    raise NotImplementedError

                if not ignoreLocal:
                    return False

        except AssertionError as e:
            print(f"ORIGIN MISMATCH {tx} {tx.origin} {origin}")
            sameOrigin = True
            if not self.allow_unsafe:
                raise e

        assert isinstance(tx, Transaction)
        assert ignoreLocal or tx.localID is not None
        assert tx.syncInfoFilled()
        assert tx.origin is not None

        if not ignoreLocal and not self.allow_unsafe:
            assert tx.origin != self.device

        return self.applyTx(
            tx, commit=commit, txCursor=txCursor,
            sync=True, idList=idList, ignoreLocal=ignoreLocal
        )

    def insertOrUpdateDay(
        self, day, commit=True, desync=True, dayEdit=True,
        origin=None, syncVerify=False, updateStamp=None,
        ignoreLocal=False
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
            if not ignoreLocal:
                currentDay.updateToMatch(day)

            dayMatched = True

            if currentDay.getID() is not None:
                if day.getIsFake() and day.getID() is None:
                    day.setID(currentDay.getID())
                    day.unfake()

        if dayEdit:
            self.dayEdit(
                day, commit=False, desync=desync,
                origin=origin, syncVerify=syncVerify,
                updateStamp=updateStamp, forgive=True
            )

        if commit:
            self.commit()

        return dayMatched

    def pushLocalTransactions(self):
        # input(f'PUSH-LOCAL-START')
        cursorAccum = Accumulator(self.database.cursor())

        startTime = time.time()
        dayRerender, pushedDays = False, []
        if hasattr(self.requester, 'pushDayStates'):
            dayRerender, pushedDays = self.pushDayStates(commit=False)
        unsyncedTxs = self.getUnsyncedLocalTxs()
        lastSyncedTx = self.getLastSyncedTx()
        syncedRawTxs, txBatch = [], []
        rerenderNeeded = dayRerender
        syncedTxs = []

        for k in range(len(unsyncedTxs)):
            unsyncedTx = unsyncedTxs[k]
            txBatch.append(unsyncedTx)
            isLastTx = k == len(unsyncedTxs) - 1

            if len(txBatch) >= self.BATCH_SIZE or isLastTx:
                results = self.pushLocalBatch(
                    lastSyncedTx, txBatch, commit=False,
                    cursorAccum=cursorAccum, executeBatch=False
                )

                lastSyncedTx, syncedTxBatch, rerender = results
                rerenderNeeded |= rerender
                print(f'LAST-SYNC-TX {k} {lastSyncedTx}')
                syncedTxs.extend(syncedTxBatch)
                txBatch.clear()

        cursorAccum.executeAll()
        self.commit()

        # input('LOCAL PUSH END')
        assert len(txBatch) == 0
        endTime = time.time()
        duration = round(endTime - startTime, 3)
        if duration > 5:
            print(f'push time taken {duration}s')

        return rerenderNeeded, unsyncedTxs

    def pushLocalBatch(
        self, lastSyncedTx, txBatch, commit=False,
        cursorAccum=None, executeBatch=False
    ):
        self.ban()
        if cursorAccum is None:
            cursor = self.database.cursor()
            cursorAccum = Accumulator(cursor)
            executeBatch = True

        rawTxBatch = [tx.toExtraDict() for tx in txBatch]
        rawLastSyncedTx = self.getRawLastSyncedTx(lastSyncedTx)
        jsonResult = self.requester.pushBatch(
            rawTxBatch, rawLastSyncedTx, dayStates=[]
        )

        if 'caughtup' not in jsonResult:
            self.unban()
            raise ValueError(f'BAD JSON RESULT {jsonResult}')
        elif jsonResult['caughtup'] is False:
            self.unban()
            raise TxMismatchError

        needsRerender = False
        syncRawBatch = jsonResult.get('transactions', [])
        syncedTxBatch = []
        snapshotMode = (
            ('days' in jsonResult) or ('day_states' in jsonResult)
        )

        if len(syncRawBatch) == 0:
            if executeBatch:
                cursorAccum.executeAll()

            self.unban()
            self.commit(commit)
            return lastSyncedTx, syncedTxBatch, needsRerender

        rawLastSyncedTx = syncRawBatch[-1]
        lastSyncedTx = Transaction(**rawLastSyncedTx)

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

            if snapshotMode:
                # The local state already reflects this local transaction.
                # In snapshot mode the server, not transaction replay,
                # decides the final state of a day, so only record that the
                # local tx has been synced instead of applying it again (it
                # may have been superseded by a newer remote snapshot).
                self.setTxSync(
                    tx, commit=False, cursor=cursorAccum
                )
                rerender = False
            else:
                item, rerender = self.syncTransaction(
                    tx, commit=False, isLocalTx=True,
                    txCursor=cursorAccum
                )

            needsRerender |= rerender

        if executeBatch:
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
        jsonResult = self.requester.getLastUpdate()

        if 'valid' not in jsonResult:
            self.logoutLocal()
        elif not jsonResult['valid']:
            self.forgetCredentials()

        return jsonResult

    def serverPing(self):
        if not self.isAuthenticated():
            return False

        if self.lastTokenRefresh is None:
            self.serverTokenRefresh()
            raise ServerPingFailed

        assert self.lastTokenRefresh is not None
        result = self.requester.ping()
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
                assert rawSlot[7] == 0
                assert rawSlot[8] is not None

                day.addRawSlot({
                    'stamp': rawSlot[1],
                    'name': rawSlot[2],
                    'duration': rawSlot[3],
                    'surplus': rawSlot[4],
                    'ID': rawSlot[5],
                    'ordering': rawSlot[6],
                    'origin': rawSlot[8],
                    'deleted': False,
                    'saved': True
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

        #print('DAYSTART', self.days)
        self.days.clear()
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
                surplus, ID, ordering, deleted, origin
            FROM timeslots 
            WHERE deleted = FALSE AND (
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
        origin=None, syncVerify=False, updateStamp=None,
        enforce=True, cursor=None
    ):
        origin = self.device if origin is None else origin
        updateStamp = self.stampMake(updateStamp)

        assert isinstance(slot, TimeSlot)
        assert slot.ordering > 128
        slot.desync(desync=desync)

        operation = QTYPES.EDIT_SLOT
        slotHash = slot.getHash(operation)
        if cursor is None:
            cursor = self.database.cursor()

        self._slotTransact(
            slot=slot, operation=operation,
            updateStamp=updateStamp, slotHash=slotHash,
            cursor=cursor, commit=False, slotUpdate=True,
            origin=origin, syncVerify=syncVerify,
            enforce=enforce
        )

        self.commit(commit)

    def _dayMake(
        self, day, ignoreFake=False, commit=True,
        desync=True, origin=None, syncVerify=False,
        rejectDefault=True, updateStamp=None
    ):
        if rejectDefault and day.isDefault():
            return day

        origin = self.device if origin is None else origin
        updateStamp = self.stampMake(updateStamp)
        day.desync(desync=desync)

        assert ignoreFake or day.getIsFake()
        assert type(commit) is bool

        if day.getID() is None:
            day.setID(self.makeDayID())

        operation = QTYPES.DAY_EDIT
        dayHash = day.getHash(operation)
        reasons = day.getReasons()
        dayStatus = day.getStatus()
        epochDays = day.getEpochDays()
        stamp = day.getStamp()

        self.cursor.execute("""
            INSERT INTO days (
                epochDays, stamp, updateStamp, status,
                comment, dayHash, origin, username, server,
                syncID, syncHash, syncStamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            epochDays, stamp, updateStamp, dayStatus,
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

        return day

    def dayEdit(
        self, day, commit=True, ignoreFake=False,
        desync=True, origin=None, syncVerify=False,
        updateStamp=None, forgive=True
    ):
        origin = self.device if origin is None else origin
        updateStamp = self.stampMake(updateStamp)
        day.desync(desync=desync)

        try:
            if day.getIsFake():
                self._dayMake(
                    day, ignoreFake=ignoreFake, commit=commit,
                    desync=desync, syncVerify=syncVerify,
                    origin=origin
                )

                return day

        except sqlite3.IntegrityError as e:
            if not day.getIsFake():
                print('DAY MAKE ALREADY EXISTS', day)
                pass

            if not day.getIsFake() and not forgive:
                raise e

        assert forgive or (not day.getIsFake() and day.ID is not None)
        operation = QTYPES.DAY_EDIT

        self._dayTransact(
            day, commit=False, updateStamp=updateStamp,
            operation=operation, dayUpdate=True,
            appendTx=True, syncVerify=syncVerify,
            origin=origin
        )

        if commit:
            self.commit()

        return day

    def _dayDestroy(self, day, commit=False):
        assert day.ID is not None
        self.cursor.execute("""
            DELETE FROM days WHERE ID = ?
        """, (day.ID,))
        self.commit(commit)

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

        try:
            assert dayHash == computed
        except AssertionError as e:
            print('HASH ASSERT FAILED')
            print(dayHash, computed, operation, day.toDict())
            raise e

        if not syncVerify:
            self.markDayChanged(
                epochDays, updateStamp, origin=origin
            )

        if appendTx:
            cursor.execute("""
                INSERT INTO transactions (
                    localID, stamp, slotHash, operation, origin,
                    data, txItem, username, server,
                    syncID, syncHash, syncStamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                day.getID(), updateStamp, dayHash, operation, origin,
                day.encode(), QTYPES.DAY, self.username, self.server,
                day.syncID, day.syncHash, day.syncStamp
            ))

        if dayUpdate:
            try:
                assert type(day.ID) is int
            except AssertionError as e:
                print(f'SLOT ASSET {day}')
                raise e

            cursor.execute("""
                UPDATE days SET
                    updateStamp = ?, status = ?,
                    comment = ?, dayHash = ?, origin = ?,
                    username = ?, server = ?,
                    syncID = ?, syncHash = ?, syncStamp = ?
                WHERE epochDays = ?
            """, (
                updateStamp, dayStatus,
                reasons, dayHash, origin,
                self.username, self.server,
                day.syncID, day.syncHash, day.syncStamp,
                epochDays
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
        stamp=None, ordering=None, commit=True, desync=True,
        trace=False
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
            tieToParent=tieToParent, saved=saved,
            trace=trace
        )

        if saved:
            self.slotMake(
                slot, commit=commit, desync=desync
            )

        return slot

    @property
    def device(self):
        return self.getDevice()

    def makeSlotID(self, cursor=None):
        if cursor is None:
            cursor = self.database.cursor()

        maxID = self.slotLastID
        if (not self.assumeID) or (self.slotLastID is None):
            cursor.execute('SELECT MAX(ID) FROM timeslots LIMIT 1')
            maxID = cursor.fetchone()[0]
            maxID = 1 if maxID is None else int(maxID)

        newMaxID = maxID + 1
        self.slotLastID = newMaxID
        return newMaxID

    def makeDayID(self, cursor=None):
        if cursor is None:
            cursor = self.database.cursor()

        maxID = self.dayLastID
        if (not self.assumeID) or (self.dayLastID is None):
            cursor.execute('SELECT MAX(ID) FROM days LIMIT 1')
            maxID = cursor.fetchone()[0]
            maxID = 1 if maxID is None else int(maxID)

        newMaxID = maxID + 1
        self.dayLastID = newMaxID
        return newMaxID

    def slotMake(
        self, slot, commit=True, desync=True,
        origin=None, syncVerify=False, updateStamp=None,
        enforce=False, cursor=None
    ):
        # print(f'{slot}')
        origin = self.device if origin is None else origin
        updateStamp = self.stampMake(updateStamp)

        assert slot.saved
        assert slot.ordering > 128
        slot.desync(desync=desync)

        operation = QTYPES.MAKE_SLOT
        if cursor is None:
            cursor = self.database.cursor()

        if not slot.hasID():
            slotID = self.makeSlotID(cursor=cursor)
            print('SLOTID', slotID)
            slot.setID(slotID)

            if origin == self.device:
                slot.setLocalID(slot.ID)
                slot.setOrigin(origin)

        slotHash = slot.getHash(operation)
        saved = "TRUE" if slot.saved else "FALSE"
        assert origin is not None
        if slot.origin is None:
            slot.setOrigin(origin)

        cursor.execute("""
            INSERT INTO timeslots (
                ID, epochDays, stamp, origin, title, duration,
                surplus, saved, ordering, updateStamp, slotHash,
                syncID, syncHash, syncStamp, username, server
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            slot.getID(), slot.epochDays, slot.stamp, origin,
            slot.name, slot.getDuration(seconds=True), slot.surplus,
            saved, slot.ordering, updateStamp, slotHash,
            slot.syncID, slot.syncHash, slot.syncStamp,
            self.username, self.server
        ))

        self._slotTransact(
            slot=slot, operation=operation,
            updateStamp=updateStamp, slotHash=slotHash,
            cursor=cursor, commit=False, origin=origin,
            syncVerify=syncVerify, slotUpdate=False,
            enforce=enforce
        )

        if commit is True:
            self.commit()

        return slot

    def slotEditOrMake(self, slot, *args, **kwargs):
        print(f'SLOTPOLI {slot} {slot.saved}')

        if slot.saved:
            self.slotEdit(slot, *args, **kwargs)
        else:
            slot.save()
            self.slotMake(slot, *args, **kwargs)

    def _slotDestroy(self, slot, commit=False):
        self.cursor.execute("""
           DELETE FROM timeslots WHERE ID = ?
       """, (slot.ID,))
        self.commit(commit)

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
            cursor = self.cursor
        if slotHash is None:
            slotHash = computed

        try:
            assert slotHash == computed
        except AssertionError as e:
            print('HASH ASSERT FAILED')
            print(slotHash, computed, operation, slot.toDict())
            raise e

        try:
            assert type(slot.ID) is int
        except AssertionError as e:
            print(f'SLOT ID FAIL {slot}')
            raise e

        if not syncVerify:
            self.markDayChanged(
                slot.epochDays, updateStamp, origin=origin
            )

        if appendTx:
            txItem = QTYPES.TIMESLOT
            cursor.execute("""
               INSERT INTO transactions (
                   localID, stamp, slotHash, operation, origin,
                   data, txItem, username, server,
                   syncID, syncHash, syncStamp
               ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ? ,?, ? ,?)
            """, (
                slot.ID, updateStamp, slotHash, operation, origin,
                slot.encode(), txItem, self.username, self.server,
                slot.syncID, slot.syncHash, slot.syncStamp
            ))

        if slotUpdate is True:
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
                slot.getID()
            ))

            try:
                updatedRows = cursor.rowcount
                assert not enforce or updatedRows > 0
                assert updatedRows <= 1
            except AssertionError as e:
                print(f'RNOT-UPDATED {slot} {origin}')
                raise e

            if showTraceback:
                # traceback.print_stack()
                assert cursor.rowcount >= 1
                print('SLOFFY', enforce, syncVerify, slot, (
                    slotHash, slot.stamp, slot.name, slot.duration,
                    slot.surplus, slot.ordering, updateStamp,
                    slot.syncID, slot.syncHash, slot.syncStamp,
                    slot.ID
                ))

                cursor.execute("""
                    SELECT * FROM timeslots WHERE ID = ?
                """, (slot.getID(),))
                self.database.commit()
                val = cursor.fetchone()
                print(val)

                # input(f'_SLOT_TRANSACT {slot} {syncVerify}')

        if commit is True:
            self.commit()

    def syncedSlotExists(self, timeslot):
        self.cursor.execute("""
            SELECT COUNT(*) FROM timeslots WHERE syncID = ?
        """, (timeslot.syncID,))
        count = int(self.cursor.fetchone()[0])
        return count > 0

    def _shiftSlotID(self, ID, newID, commit=False):
        self.cursor.execute("""
            SELECT origin FROM timeslots WHERE ID = ?
        """, (ID,))
        origin = self.cursor.fetchone()
        origin = origin[0]
        assert origin != self.getDevice()
        print('SLOT SHIFT TARGET IS FOREIGN', ID, newID)

        self.cursor.execute("""
           UPDATE timeslots SET ID = ? WHERE ID = ?
       """, (newID, ID))
        self.commit(commit)

    def _slotUndelete(self, slot, updateStamp, commit=False):
        try:
            self.cursor.execute("""
                UPDATE timeslots 
                SET deleted = "FALSE", updateStamp = ?
                WHERE ID = ?
            """, (
                updateStamp, slot.ID
            ))
        except sqlite3.IntegrityError as e:
            print('UNDELETE FAIL', slot, slot.ID, updateStamp)
            raise e

        self.commit(commit)

    def slotDelete(
        self, slot, commit=True, desync=True,
        origin=None, syncVerify=False, updateStamp=None,
        enforce=True, cursor=None
    ):
        origin = self.device if origin is None else origin
        updateStamp = self.stampMake(updateStamp)
        print('SLOT-DELEE', slot)

        slot.desync(desync=desync)
        operation = QTYPES.DELETE_SLOT
        assert slot.deleted

        if cursor is None:
            cursor = self.database.cursor()

        assert slot.ID is not None
        slotHash = slot.getHash(operation)
        cursor.execute("""
            UPDATE timeslots SET deleted = 'TRUE' WHERE ID = ?
        """, (slot.ID,))

        self._slotTransact(
            slot=slot, operation=operation,
            updateStamp=updateStamp, slotHash=slotHash,
            origin=origin, syncVerify=syncVerify,
            slotUpdate=False, enforce=enforce,
            cursor=cursor
        )

        self.commit(commit)

    def slotSwapOrder(
        self, oldSlot, newSlot, commit=True, desync=True,
        origin=None, syncVerify=False
    ):
        origin = self.device if origin is None else origin
        oldSlot.desync(desync=desync)
        newSlot.desync(desync=desync)

        self.slotEditOrMake(
            oldSlot, commit=False, desync=desync,
            origin=origin, syncVerify=syncVerify
        )

        self.slotEditOrMake(
            newSlot, commit=False, desync=desync,
            origin=origin, syncVerify=syncVerify
        )

        self.commit(commit)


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
