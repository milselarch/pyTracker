import datetime
import TimeDay
import TimeSlot

import copy
import threading
import datetime
import hashlib
from mTypes import FrozenDict
import mTypes
import sqlite3
import config
import time
import re

conf = config.config()
TimeSlot = TimeSlot.TimeSlot
Day = TimeDay.Day

"""
v0-20:
------------------------------------
added public option slots and validation

v0-10:
------------------------------------
added self.filename, recording filename when opening
"""
Datetime = datetime.datetime


class History(object):
    def __init__(self):
        self.lastFilename = None
        self.filename = None
        self.databaseFile = None
        self.loadType = None
        self.database = None
        self.cursor = None
        self.days = []
        self.mapping = {}

    def __len__(self):
        return len(self.days)

    def __getitem__(self, item):
        if type(item) == int:
            return self.days[item]
        
        elif type(item) == str:
            return self.mapping[item]
            
    """
    def __getattr__(self,*args):
        print(23423)
        print(*args)
    """

    def index(self, day):
        for k in range(len(self.days)):
            if self.days[k] == day:
                return k

        return -1
    
    def readChunks(self,filename='slot history.txt'):
        print("FOLEOPNE", filename)

        rawData = open(filename).read()
        regex = re.compile("-{5,}").findall(rawData)
        for r in regex:
            assert(r == '----------------')
            # assert length of seperator is correct
            
        #print(regex)
        rawData = rawData.split('----------------')
        #print(rawData)

        for k in range(len(rawData)):
            rawData[k] = rawData[k].rstrip()
            rawData[k] = rawData[k].split('\n')
            rawData[k] = [s.strip() for s in rawData[k]]

            if k != 0:
                assert rawData[k][0] == ''
                rawData[k] = rawData[k][1:]
                
            #print(rawData[k])
                        
        return rawData

    def filterDate(self,date):
        return self.oldFilterDate(date)

    def oldFilterDate(self,date):
        valid = True
        debt = None

        if 'C ' in date:
            date = date[date.index('C ')+1:].strip()
            valid = 'C'
        if 'S ' in date:
            date = date[date.index('S ')+1:].strip()
        if 'F ' in date:
            date = date[date.index('F ')+1:].strip()
            valid = 'F'
        if 'X ' in date:
            date = date[date.index('X ')+1:].strip()
            valid = False
        if 'N ' in date:
            date = date[date.index('N ')+1:].strip()
            valid = False
        
        if ' ' in date:
            #print(date)
            debt = date[date.index(' '):].strip()
            if debt[-1] == '.': debt.replace('.','.5')
            debt = float(debt)
            
            #print(debt)
            date = date[:date.index(' ')]

        if ':' in date:
            raise ValueError("WHY HAS ':'",date)

        return date, valid, debt

    def getSlots(self,chunk):
        slots = chunk
        if '' in chunk:
            slots = chunk[:chunk.index('')]
            reasons = chunk[chunk.index(''):]
            while '' in reasons:
                reasons.remove('')

        else:
            reasons = []

        return(slots,reasons)

    def getDay(
            self, rawSlots, date, valid, reasons,
            debt=None, fake=False, editable=False
        ):
        # chunk this wth the data
        slots, i = [], 0
        #print(debt)

        day = TimeDay.Day(
            date, reasons, valid,
            debt=debt, fake=fake, editable=editable
        )
        
        while i < len(rawSlots):
            rawSlot = rawSlots[i]
            
            if '0.5 ' in rawSlot and rawSlot.index('0.5 ') == 0:
                rawSlot = rawSlot[rawSlot.index('0.5 ')+4:]
                slot = {'name': rawSlot, 'duration': 0.5}

            elif re.match('^:\d{0,2}\s.+', rawSlot):
                rawTimeText = (rawSlot[1:rawSlot.index(' ')])
                minutes = int(rawTimeText)
                rawSlot = rawSlot[rawSlot.index(' ') + 1:]
                slot = {'name': rawSlot, 'duration': minutes / 60}

            elif re.match('^1?\d?:[1-5]?\d?:[1-5]?\d?\s.+', rawSlot):
                # :33:54 XXX  :33 XXX
                rawTimeText = (rawSlot[:rawSlot.index(' ')])
                sections = tuple(map(int, [
                    '0' if chunk == '' else chunk
                    for chunk in rawTimeText.split(':')]
                ))

                if len(sections) == 1:
                    seconds = sections[0] * 60
                elif len(sections) == 2:
                    seconds = sections[0] * 60 + sections[1]
                elif len(sections) == 3:
                    hh, mm, ss = sections
                    seconds = hh * 3600 + mm * 60 + ss
                else:
                    raise SyntaxError(f'TOO MANY COLONS {sections}')

                rawSlot = rawSlot[rawSlot.index(' ')+1:]
                slot = {'name': rawSlot, 'duration': seconds/3600}

            elif re.match('^:\d{0,2}:\d{0,2}\s.+', rawSlot):
                seconds = (rawSlot[1:rawSlot.index(' ')])

                if ":" in seconds:
                    # :33:54
                    parts = seconds.split(':')
                    parts = [0 if s == '' else int(s) for s in parts]
                    assert len(parts) == 2
                    seconds = parts[0] * 60 + parts[1]
                else:
                    # :33
                    seconds = int(seconds) * 60

                rawSlot = rawSlot[rawSlot.index(' ') + 1:]
                slot = {'name': rawSlot, 'duration': seconds / 3600}

            else:
                slot = {'name': rawSlot, 'duration': 1}
                #sequence.append((1,slot))

            if slot['name'] == 'socialised':
                slot['surplus'] = 1
            elif slot['name'][0] in '+-':
                slot['surplus'] = 1 if slot['name'][0] == '+' else -1
                slot['name'] = slot['name'][1:]
            else:
                slot['surplus'] = 0
                
            i += 1
            slot['durationAsHours'] = True
            # print(slot)
            day.addRawSlot(slot)

        """
        slots.append(
            {'name': 'test', 'duration': 1214/3600, 'surplus': 1}
            )
        """

        return day

    def assertNotEmpty(self):
        #print(self.days)
        assert len(self.days) != 0

    def dateFromString(self, date):
        date = Datetime.strptime(date, "%d-%m-%Y")
        return date

    def stringFromDate(self, date):
        formatString = '{d.day}-{d.month}-{d.year}'
        dateString = formatString.format(d=date)
        return dateString

    def patchDays(self, days):
        patchedDays = []
        todayStringDate = self.stringFromDate(Datetime.now())
        lastDay = days[-1]
        today = self.getDay(
            editable=lastDay.editable,
            date=todayStringDate,
            rawSlots=[],
            reasons=[],
            valid=False,
            debt=None,
            fake=True
        )

        if today.getEpochDays() > lastDay.getEpochDays():
            self.mapping[today.date] = today
            days.append(today)

        for k in range(len(days)):
            day = days[k]
            debt = day.debt
            patchedDays.append(days[k])
            # print('DEBT', debt)
            # print(day.date)

            if k != len(days) - 1:
                nextDay = days[k + 1]
                nextDate = self.dateFromString(nextDay.date)
                date = self.dateFromString(day.date)
                daysBetween = (nextDate - date).days
                if daysBetween < 1:
                    print('DUPLICATE DATE', nextDay.date)

                assert daysBetween >= 1

                extraDays = 1
                while daysBetween > 1:
                    newDate = date + datetime.timedelta(days=extraDays)
                    newDateString = self.stringFromDate(newDate)
                    newDay = self.getDay(
                        editable=day.editable,
                        date=newDateString,
                        rawSlots=[],
                        reasons=[],
                        valid=False,
                        debt=None,
                        fake=True
                    )

                    # print(newDay.date, 'NEW', day.date, nextDay.date)
                    # print('NEWDATESTRING', day.date, newDay.date, nextDay.date)
                    # input('MEH >> ')
                    self.mapping[newDay.date] = newDay
                    patchedDays.append(newDay)
                    daysBetween -= 1
                    extraDays += 1

        prevDay = None
        for i in range(len(patchedDays)):
            currentDay = patchedDays[i]
            nextDay = None

            if i < len(patchedDays) - 1:
                nextDay = patchedDays[i + 1]
                currentDay.nextDay = nextDay

            if prevDay is not None:
                currentDay.prevDay = prevDay

            prevDay = currentDay

        return patchedDays

    def fillDebt(self, days):
        pass

    def _fillDebt(self, days):
        dentalSessions = {'B': 0, 'F': 0, 'W': 0}
        prevDebt = 0

        for k in range(len(days)):
            if days[k].debt is None:
                prevDebt += days[k].getSurplus()
                days[k].getDental(dentalSessions)
                days[k].debt = prevDebt

            else:
                prevDebt = days[k].debt

        return days

    def getUnupdatedSlots(self):
        self.cursor.execute("""
        SELECT 
            ID AS localID,
            stamp AS stamp,
            title AS title,
            duration AS duration,
            surplus AS surplus,
            ordering AS ordering,
            deleted AS deleted
        FROM timeslots
        WHERE localID NOT IN (
            SELECT localID
            FROM transactions
        )

        UNION

        SELECT 
            timeslots.ID AS localID,
            timeslots.stamp AS stamp,
            timeslots.title AS title,
            timeslots.duration AS duration,
            timeslots.surplus AS surplus,
            timeslots.ordering AS ordering,
            timeslots.deleted AS deleted
        FROM (
            transactions JOIN timeslots
            ON transactions.localID = timeslots.ID
            AND transactions.slotHash != timeslots.slotHash
        ) AS t
        INNER JOIN (
            SELECT localID, MAX(stamp) AS stamp, slotHash
            FROM transactions
            GROUP BY localID
        ) AS t2 ON (
           t.localID = t2.localID AND
           t.stamp = t2.stamp
        )
        """)

    def coverTransactions(self):
        self.getUnupdatedSlots()

        while True:
            row = self.cursor.fetchone()
            if row is None:
                break

            (ID, stamp, title, duration, surplus,
                ordering, deleted
            ) = row

            assert deleted in ('TRUE', 'FALSE')
            deleted = {'TRUE': True, 'FALSE': False}[deleted]

            slot = TimeSlot(
                parentDay=None, name=title, duration=duration,
                surplus=surplus, ID=ID, ordering=ordering,
                tieToParent=False, stamp=stamp, deleted=deleted
            )

            self.slotEdit(slot, commit=False)
            # print("ROW", row)

        self.database.commit()

    def readDatabase(self, databaseFile=None, output=False):
        self.loadType = 'database'

        if databaseFile is None:
            if self.databaseFile is None:
                databaseFile = 'slot history.txt'
            else:
                databaseFile = self.databaseFile

        else:
            self.databaseFile = databaseFile

        self.lastFilename = databaseFile
        self.database = sqlite3.connect(databaseFile)
        self.cursor = self.database.cursor()
        self.cursor.execute("""
            SELECT epochDays, status, comment FROM days
            ORDER BY epochDays
        """)
        rawDays = self.cursor.fetchall()
        days = []

        for rawDay in rawDays:
            epochDays, dayStatus, comment = rawDay
            if dayStatus in ('0', '1'):
                dayStatus = {'0': False, '1': True}[dayStatus]

            self.cursor.execute("""
                SELECT stamp, title, duration, surplus, ID, ordering, deleted
                FROM timeslots 
                WHERE (epochDays = ? AND deleted = "FALSE")
                ORDER BY ordering, stamp, ID
            """, (epochDays,))

            rawDate = Datetime.fromtimestamp(epochDays * 24 * 3600)
            dateString = self.stringFromDate(rawDate)
            rawSlots = self.cursor.fetchall()
            timeSlots = []

            day = TimeDay.Day(
                editable=True,
                date=dateString,
                reasons=[comment],
                valid=dayStatus,
                debt=None
            )

            for rawSlot in rawSlots:
                assert rawSlot[6] == 'FALSE'

                day.addRawSlot({
                    'stamp': rawSlot[0],
                    'name': rawSlot[1],
                    'duration': rawSlot[2],
                    'surplus': rawSlot[3],
                    'ID': rawSlot[4],
                    'ordering': rawSlot[5],
                    'deleted': False
                })

            self.mapping[day.date] = day
            days.append(day)

        days = self.patchDays(days)
        # days = self.fillDebt(days)
        self.days = days
        return days

    def slotEdit(self, slot, commit=True):
        operation = "EDIT"
        slotHash = slot.getHash(operation)
        cursor = self.database.cursor()
        cursor.execute("""
            INSERT INTO transactions (
                localID, stamp, slotHash, operation, data
            ) VALUES (?, ?, ?, ?, ?)
        """, (
            slot.ID, int(time.time()), slotHash, operation,
            slot.encode()
        ))

        cursor.execute("""
            UPDATE timeslots
            SET
                slotHash = ?, stamp = ?, title = ?,
                duration = ?, surplus = ?, ordering = ?
            WHERE ID = ?
        """, (
            slotHash, slot.stamp, slot.name, slot.duration,
            slot.surplus, slot.ordering, slot.ID
        ))

        if commit:
            self.database.commit()

    def slotMake(
        self, epochDays, stamp, ordering, title,
        duration, surplus, saved=True, parentDay=None,
        tieToParent=False
    ):
        operation = "MAKE"
        cursor = self.database.cursor()
        cursor.execute("""
            INSERT INTO timeslots (
                epochDays, stamp, origin, title, duration,
                surplus, saved, ordering
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            epochDays, stamp, conf["ID"], title,
            duration, surplus, saved, ordering
        ))

        self.database.commit()

        cursor.execute("""
            SELECT ID FROM timeslots
            WHERE stamp = ?
            LIMIT 1
        """, (stamp,))

        ID = cursor.fetchone()[0]
        slot = TimeSlot(
            ID=ID, parentDay=parentDay, name=title,
            duration=duration, surplus=surplus, stamp=stamp,
            ordering=stamp, tieToParent=tieToParent
        )

        slotHash = slot.getHash(operation)
        cursor.execute("""
            UPDATE timeslots SET slotHash = ? WHERE ID = ?
        """, (slot.ID, slotHash))
        cursor.execute("""
            INSERT INTO transactions (
                localID, stamp, slotHash, operation, data
            ) VALUES (?, ?, ?, ?, ?)
        """, (
            slot.ID, int(time.time()), slotHash, operation,
            slot.encode()
        ))

        self.database.commit()
        return slot

    def slotDelete(self, slot):
        cursor = self.database.cursor()
        operation = "DELETE"
        assert slot.deleted
        ID = slot.ID

        slotHash = slot.getHash(operation)
        self.cursor.execute("""
            UPDATE timeslots
            SET deleted = 'TRUE', slotHash = ?
            WHERE ID = ?
        """, (slotHash, ID))
        cursor.execute("""
            INSERT INTO transactions (
                localID, stamp, slotHash, operation, data
            ) VALUES (?, ?, ?, ?, ?)
        """, (
            slot.ID, int(time.time()), slotHash, operation,
            slot.encode()
        ))

        self.database.commit()

    def slotSwapOrder(self, oldSlot, newSlot):
        stamp = int(time.time())
        prevOrdering = oldSlot.ordering
        ordering = newSlot.ordering
        operation = "SWAP_ORDER"

        print("SWAPPY", prevOrdering, ordering)
        cursor = self.database.cursor()

        self.cursor.execute("""
            SELECT * FROM timeslots
            WHERE ordering in (?, ?)
        """, (
            ordering, prevOrdering,
        ))

        results = cursor.fetchall()
        print("RESULTS-BEF", results)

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

        swapHash = newSlot.getSwapHash(newSlot, oldSlot, operation)
        cursor.executemany("""
            UPDATE timeslots SET slotHash = ? WHERE ID = ?
        """, (
            (newSlot.ID, swapHash), (oldSlot.ID, swapHash)
        ))
        cursor.executemany("""
            INSERT INTO transactions (
                localID, stamp, slotHash, operation, data
            ) VALUES (?, ?, ?, ?, ?)
        """, (
            (oldSlot.ID, stamp, swapHash, operation, oldSlot.encode()),
            (newSlot.ID, stamp, swapHash, operation, newSlot.encode())
        ))

        self.database.commit()
        self.cursor.execute("""
            SELECT * FROM timeslots
            WHERE ordering in (?, ?)
        """, (
            ordering, prevOrdering,
        ))

        results = cursor.fetchall()
        print("RESULTS-AFT", results)

    def read(self, filename=None, output=False):
        self.loadType = 'file'

        if filename == None:
            if self.filename == None:
                filename = 'slot history.txt'
            else:
                filename = self.filename

        else:
            self.filename = filename

        self.lastFilename = filename
        data = self.readChunks(filename)
        self.mapping = {}

        days = []
        prevDate = ''
        prevDebt = 0
        prevValid = False
        debt = 0

        for k in range(len(data)):
            #print(data[k])
            date, valid = '', None
            
            if k != len(data) - 1:
                header = data[k][-1]
                del data[k][-1]
                date, valid, debt = self.filterDate(header)

            #print(date, prevDebt, debt)
            slots, reasons = self.getSlots(data[k])

            if k != 0:
                day = self.getDay(
                    slots, prevDate, prevValid, reasons, prevDebt
                )

                assert '-' in day.date
                self.mapping[day.date] = day
                days.append(day)
                
            prevDate = date
            prevValid = valid
            prevDebt = debt

        days = self.patchDays(days[::-1])
        # days = self.fillDebt(days)
        self.days = days

        if output:
            return


if __name__ == '__main__':
    hist = History()
    hist.readDatabase('history.db')
    #days = hist.read()
    #for day in days:
    #    print(day['slots'],day['half-slots'])
