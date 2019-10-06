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

"""
v0-20:
------------------------------------
added public option slots and validation

v0-10:
------------------------------------
added self.filename, recording filename when opening
"""
import dateutil.parser as dparser
import datetime

Datetime = datetime.datetime


class TimeSlot(object):
    def __init__(
        self, parentDay, name, duration, surplus,
        ID=None, ordering=None, stamp=None,
        durationAsHours=False, bind=False,
        tieToParent=True
    ):
        if durationAsHours:
            duration *= 3600

        assert not tieToParent or isinstance(parentDay, Day)
        self.callbacks = []
        self.day = parentDay
        self.name = name
        self.duration = duration
        self.surplus = surplus
        self.surplus = surplus
        self.ordering = ordering
        self.stamp = stamp
        self.ID = ID

        if bind:
            self.day.slotAdd(self)

    def toDict(self):
        return {
            'name': self.name,
            'duration': self.duration,
            'surplus': self.surplus,
            'ordering': self.ordering,
            'stamp': self.stamp,
            'ID': self.ID
        }

    def encode(self):
        return str(self.toDict()).encode()

    def getHash(self, header=""):
        m = hashlib.shake_128()
        encoded_header = str(header).encode()
        m.update(encoded_header)
        data = self.encode()
        m.update(data)
        return m.hexdigest(32)

    def setName(self, name):
        self.name = name
        self.triggerCallback('name')

    def setDuration(self, duration):
        self.duration = duration
        self.triggerCallback('duration')

    def setSurplus(self, surplus):
        print("SURCHANGE-P", self.day.getHours())
        self.surplus = surplus
        print("SURCHANGE-A", self.day.getHours())
        self.triggerCallback('surplus')

    def setOrdering(self, ordering):
        self.ordering = ordering
        self.triggerCallback('ordering')

    def triggerCallback(self, itemName):
        for callback in self.callbacks:
            callback(self, itemName)

    def addCallback(self, newCallback, check=True):
        assert check and not (newCallback in self.callbacks)
        self.callbacks.append(newCallback)

    def removeCallback(self, callback, check=True):
        assert check and (callback in self.callbacks)
        self.callbacks.remove(callback)

    def getDuration(self, seconds=True):
        # print("DURATION-SLOT", self.duration)
        if not seconds:
            return self.duration / 3600

        return self.duration

    def delete(self):
        self.day.remove(self.ID)
        self.triggerCallback('deletion')

    def __getitem__(self, item):
        if item == 'name':
            return self.name
        elif item == 'duration':
            return self.duration
        elif item == 'surplus':
            return self.surplus
        elif item == 'ordering':
            return self.ordering
        elif item == 'stamp':
            return self.stamp
        elif item == 'ID':
            return self.ID
        else:
            raise KeyError(f'INVALID SLOT ITEM: {item}')

    def isDental(self, name=None):
        if name is None:
            name = self.name

        return self.day.isDentalName(name)


class Day(object):
    RECORDS = {}
    FLAGS = mTypes.Enum('B', 'W', 'F')
    FLAG_DEPLETES = {FLAGS.B: 2, FLAGS.W: 2, FLAGS.F: 1}

    def __init__(
            self, date, reasons, valid,
            debt=0, fake=False, editable=False, ID=None,
            timeSlots=None
        ):
        if timeSlots is None:
            timeSlots = []

        self.ID = ID
        self.date = date
        self.editable = editable
        self.timeSlots = timeSlots
        self.reasons = reasons
        self.valid = valid
        self.fake = fake

        self.callbacks = []
        self.dentalSessions = None

        self.nextDay = None
        self.prevDay = None

        self.debt = debt
        self.dental = None
        # print(date,self.getValid())

        """
        pattern = re.compile("([0-9]+)-([0-9]+)-([0-9]+)")
        groups = pattern.match(date).groups()
        dd, mm, yy = [int(value) for value in groups]
        self.datetime = datetime.datetime(yy, mm, dd)
        type(self).RECORDS[self.datetime] = self
        """

    def __len__(self):
        return len(self.timeSlots)

    def addRawSlot(self, rawSlot):
        self.slotAdd(TimeSlot(
            parentDay=self, **rawSlot
        ))

    def getIndex(self):
        index, day = 0, self

        while day.prevDay is not None:
            day = day.prevDay
            index += 1

        return index

    def remove(self, ID):
        assert ID is not None
        self.timeSlots = list(filter(
            lambda slot: slot.ID != ID,
            self.timeSlots
        ))

    def getDatetime(self):
        pattern = re.compile("([0-9]+)-([0-9]+)-([0-9]+)")
        groups = pattern.match(self.date).groups()
        dd, mm, yy = [int(value) for value in groups]
        date = datetime.datetime(yy, mm, dd)
        return date

    def getEpochDays(self):
        date = self.getDatetime()
        days = (date - datetime.datetime(1970, 1, 1)).days
        return days

    def encode(self):
        return {
            'ID': self.ID,
            'date': self.date,
            'timeSlots': self.timeSlots,
            'reasons': self.reasons,
            'valid': self.valid,
            'debt': self.getDebt()
            }

    def getDebtHours(self):
        return self.getDebt(False)

    def getSurplus(self, seconds=True):
        return sum([
            slot.surplus * slot.getDuration(seconds=seconds)
            for slot in self.timeSlots
            ])

    def slotAdd(self, slot):
        assert slot not in self.timeSlots
        self.timeSlots.append(slot)
        slot.addCallback(self.onSlotChange)

    def resetCarries(self):
        self.dentalSessions = None
        self.debt = None

    def resetAllCarries(self):
        day = self

        while day is not None:
            day.resetCarries()
            day = day.nextDay

    def onSlotChange(self, slot, changeType):
        for callback in self.callbacks:
            self.resetAllCarries()
            callback(self, slot, changeType)

    def addCallback(self, newCallback, check=True):
        assert check and not (newCallback in self.callbacks)
        self.callbacks.append(newCallback)

    def removeCallback(self, callback, check=True):
        assert check and (callback in self.callbacks)
        self.callbacks.remove(callback)

    @staticmethod
    def isDentalSlot(slot):
        return (
            Day.isDentalName(slot['name']) and
            slot.surplus == 1
        )

    @staticmethod
    def isDentalName(name):
        regexFlags = "([BWF])?" * 3
        pattern = re.compile('dental care: %s(?: .*)?$' % regexFlags)
        regex = pattern.match(name)
        return regex is not None

    def getSocialisedTime(self, seconds=True):
        duration = self.getSocialisedHours()
        return duration if seconds else duration / 3600

    def getSocialisedHours(self):
        duration = 0

        for slot in self.timeSlots:
            if self.isDentalSlot(slot):
                duration += slot.getDuration(seconds=False)

        duration += self.getSlotsHourCount('walk', 'socialised')
        return duration

    def _assignDental(self, sessions):
        #print(self.date, sessions)
        self.dental = copy.deepcopy(sessions)

    def getDebt(self, seconds=True):
        if self.debt is None:
            if self.prevDay is not None:
                day, propagateDays = self.prevDay, []

                while day.debt is None:
                    # collect all days with unfilled debt
                    propagateDays.append(day)
                    day = day.prevDay
                for day in reversed(propagateDays):
                    # propagate the filling of all debts
                    day.getDebt()

                assert self.prevDay.debt is not None
                prevDebt = self.prevDay.getDebt()
                self.debt = prevDebt + self.getSurplus()
            else:
                # first day's debt is surplus
                self.debt = self.getSurplus()

        assert self.debt is not None
        return self.debt if seconds else self.debt / 3600

    def getDental(self):
        if self.dentalSessions is None:
            session = FrozenDict(_freeze=False)
            session.loadTemplate(self.FLAGS, default=0)
            pattern = re.compile(
                "dental care: ([BWF])?([BWF])?([BWF])?(?: .*)?$"
            )

            for slot in self.timeSlots:
                regex = pattern.match(slot['name'])
                if regex is None:
                    continue

                matches = regex.groups()
                # print(matches)

                for flag in matches:
                    if flag in session:
                        session[flag] += 1

            if self.prevDay is not None:
                day, propagateDays = self.prevDay, []

                while day.dentalSessions is None:
                    # collect all days with unfilled debt
                    propagateDays.append(day)
                    day = day.prevDay
                for day in reversed(propagateDays):
                    # propagate the filling of all debts
                    day.getDental()

                prevsess = self.prevDay.dentalSessions
                assert prevsess is not None
                for flag in session:
                    carry = prevsess[flag] - self.FLAG_DEPLETES[flag]
                    session[flag] += max(carry, 0)

                session.freeze()

            self.dentalSessions = session

        assert self.dentalSessions is not None
        return self.dentalSessions

    def isDentalValid(self):
        dental = self.getDental()
        print(self.date, dental)

        for flag in dental:
            if dental[flag] < self.FLAG_DEPLETES[flag]:
                return False

        return True

    def getHours(self):
        return sum([
            slot.getDuration(seconds=False)
            for slot in self.timeSlots
        ])

    def getSlotsHourCount(self, *slotNames):
        hours = 0

        for name in slotNames:
            hours += sum([
                slot.getDuration(seconds=False)
                for slot in self.timeSlots
                if slot.name == name
                ])

        return hours

    def getValid(self):
        valid = self.valid
        hours = self.getHours()
        socialised = 'socialised' in [
            slot.name for slot in self.getSlots(0.5, False)
            ] or self.isDentalValid()

        # print("VALID SIGN", valid, hours, socialised)
        if valid == 'F':
            valid = (hours >= 6) and socialised
        elif valid == 'C':
            valid = socialised

        # print('VALID HOURS', valid, hours)
        valid &= (hours >= 3)
        return valid

    def getSlots(self, duration=None, seconds=True):
        if duration is None:
            return [slot for slot in self.timeSlots]
        else:
            return [
                slot for slot in self.timeSlots
                if (slot.getDuration(seconds) == duration)
                ]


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
        return(len(self.days))

    def __getitem__(self,item):
        if (type(item) == int):
            return(self.days[item])
        
        elif type(item) == str:
            return(self.mapping[item])
            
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

        day = Day(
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
            day.addRawSlot(slot)

        """
        slots.append(
            {'name': 'test', 'duration': 1214/3600, 'surplus': 1}
            )
        """

        return(day)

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
            ordering AS ordering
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
            timeslots.ordering AS ordering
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

    def addEditTransaction(self, slot):
        operation = "EDIT"
        hash = slot.getHash(operation)
        cursor = self.database.cursor()
        cursor.execute("""
            INSERT INTO transactions (
                localID, stamp, slotHash, operation, data
            ) VALUES (?, ?, ?, ?, ?)
        """, (
            slot.ID, int(time.time()), hash, operation,
            slot.encode()
        ))

        cursor.execute("""
            UPDATE timeslots
            SET
                slotHash = ?, stamp = ?, title = ?,
                duration = ?, surplus = ?, ordering = ?
            WHERE ID = ?
        """, (
            hash, slot.stamp, slot.name, slot.duration,
            slot.surplus, slot.ordering, slot.ID
        ))

    def coverTransactions(self):
        self.getUnupdatedSlots()

        while True:
            row = self.cursor.fetchone()
            if row is None:
                break

            ID, stamp, title, duration, surplus, ordering = row
            slot = TimeSlot(
                parentDay=None, name=title, duration=duration,
                surplus=surplus, ID=ID, ordering=ordering,
                tieToParent=False, stamp=stamp
            )

            self.addEditTransaction(slot)
            print("ROW", row)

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
                SELECT stamp, title, duration, surplus, ID, ordering
                FROM timeslots WHERE epochDays = ?
                ORDER BY ordering, stamp, ID
            """, (epochDays,))

            rawDate = Datetime.fromtimestamp(epochDays * 24 * 3600)
            dateString = self.stringFromDate(rawDate)
            rawSlots = self.cursor.fetchall()
            timeSlots = []

            day = Day(
                editable=True,
                date=dateString,
                reasons=[comment],
                valid=dayStatus,
                debt=None
            )

            for rawSlot in rawSlots:
                day.addRawSlot({
                    'stamp': rawSlot[0],
                    'name': rawSlot[1],
                    'duration': rawSlot[2],
                    'surplus': rawSlot[3],
                    'ID': rawSlot[4],
                    'ordering': rawSlot[5]
                })

            self.mapping[day.date] = day
            days.append(day)

        days = self.patchDays(days)
        # days = self.fillDebt(days)
        self.days = days
        return days

    def slotMake(
        self, epochDays, stamp, ordering, title,
        duration, surplus, saved=True
    ):
        self.cursor.execute("""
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

        self.cursor.execute("""
            SELECT ID FROM timeslots
            WHERE stamp = ?
            LIMIT 1
        """, (stamp,))

        ID = self.cursor.fetchone()[0]
        return ID

    def slotDelete(self, ID):
        self.cursor.execute("""
            DELETE FROM timeslots WHERE ID = ?
        """, (ID,))

        self.database.commit()

    def slotEdit(self, slot):
        self.addEditTransaction(slot)
        self.database.commit()

    def swapOrder(self, prevOrdering, ordering):
        print("SWAPPY", prevOrdering, ordering)
        self.cursor.execute("""
            SELECT * FROM timeslots
            WHERE ordering in (?, ?)
        """, (
            ordering, prevOrdering,
        ))

        results = self.cursor.fetchall()
        print("RESULTS-BEF", results)

        self.cursor.execute("""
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

        self.cursor.execute("""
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

        self.database.commit()

        self.cursor.execute("""
            SELECT * FROM timeslots
            WHERE ordering in (?, ?)
        """, (
            ordering, prevOrdering,
        ))

        results = self.cursor.fetchall()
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
