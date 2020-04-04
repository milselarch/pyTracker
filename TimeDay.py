import copy
import threading
import datetime
import hashlib
import CmdTypes
from mTypes import FrozenDict
import mTypes
import sqlite3
import config
import time
import json
import re

conf = config.config()

QTYPES = CmdTypes.CmdTypes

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
import TimeSlot

Datetime = datetime.datetime


class Day(object):
    RECORDS = {}
    FLAGS = mTypes.Enum('B', 'W', 'F')
    FLAG_DEPLETES = {FLAGS.B: 2, FLAGS.W: 2, FLAGS.F: 1}
    DEFAULT_DAY_STATUS = 'F'

    def __init__(
        self, date, reasons, valid=None,
        debt=0, fake=True, editable=False, ID=None,
        timeSlots=None, asEpochDays=False, syncID=None,
        syncHash=None, syncStamp=None
    ):
        # print("FFS", fake, editable)
        if not fake:
            assert type(ID) == int
        else:
            assert ID is None

        if valid is None:
            valid = self.DEFAULT_DAY_STATUS

        assert ID is None or type(ID) == int
        if timeSlots is None:
            timeSlots = []

        if not asEpochDays:
            assert type(date) == str
            datetimeObject = self.getDatetime(date)
            epochDays = self.getEpochDays(datetimeObject)
            self.epochDays = epochDays
            date = self.toDatestring(epochDays)
        else:
            assert type(date) == int
            self.epochDays = date
            date = self.toDatestring(date)

        self.ID = ID
        self.date = date
        self.editable = editable
        self.timeSlots = timeSlots
        self.reasons = reasons
        self.valid = valid
        self.fake = fake

        self.syncID = syncID
        self.syncHash = syncHash,
        self.syncStamp = syncStamp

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

    def setID(self, ID):
        assert type(ID) == int
        self.ID = ID

    def desync(self, desync=True):
        if desync:
            self.syncStamp = None
            self.syncHash = None
            self.syncID = None

    def __len__(self):
        return len(self.timeSlots)

    @property
    def dateobj(self):
        return self.getDatetime()

    def getHash(self, header="", data=None):
        if data is None:
            data = self.toDict()

        m = hashlib.shake_128()
        encoded_header = str(header).encode()
        m.update(encoded_header)
        m.update(str(data).encode())
        return m.hexdigest(32)

    def validate(self, slot):
        return isinstance(slot, TimeSlot.TimeSlot)

    def addRawSlot(self, rawSlot):
        return TimeSlot.TimeSlot(
            parentDay=self, tieToParent=True, **rawSlot
        )

    def getIndex(self):
        index, day = 0, self

        while day.prevDay is not None:
            day = day.prevDay
            index += 1

        return index

    def removeByID(self, ID):
        assert ID is not None
        self.timeSlots = list(filter(
            lambda slot: slot.ID != ID,
            self.timeSlots
        ))

    @staticmethod
    def toDatetime(date):
        pattern = re.compile("([0-9]+)-([0-9]+)-([0-9]+)")
        groups = pattern.match(date).groups()
        dd, mm, yy = [int(value) for value in groups]

        try:
            date = datetime.datetime(yy, mm, dd)
        except ValueError as error:
            print(f"DATETIME {(yy, mm, dd)}")
            raise error

        return date

    def getDatetime(self, datestr=None):
        datestr = self.date if datestr is None else datestr
        return self.toDatetime(datestr)

    def getStamp(self):
        return self.getDatetime().timestamp()

    @classmethod
    def toEpochDays(cls, dateobj):
        if type(dateobj) == str:
            dateobj = cls.toDatetime(dateobj)

        days = (dateobj - datetime.datetime(1970, 1, 1)).days
        return days

    def getEpochDays(self, dateobj=None):
        date = dateobj
        if dateobj is None:
            date = self.getDatetime()
        elif type(dateobj) == str:
            date = self.getDatetime(dateobj)

        return self.toEpochDays(date)

    @staticmethod
    def toDatestring(epochDays):
        epoch = datetime.datetime(1970, 1, 1)
        dateobj = epoch + datetime.timedelta(days=epochDays)
        string = dateobj.strftime("%d-%m-%Y")
        return string

    def setComments(self, comments):
        self.setReasons(reasons=comments)

    def setReasons(self, reasons):
        if type(reasons) == list:
            reasons = tuple(reasons)

        self.reasons = reasons

    def getComments(self):
        return self.getReasons()

    def getReasons(self):
        reasons = self.reasons
        if type(reasons) in (list, tuple):
            reasons = "\n".join(reasons)

        reasons = reasons.strip()
        return reasons

    def _encode(self):
        return str(self.toDict())

    def encode(self):
        return self.jsonEncode()

    def jsonEncode(self, item=None):
        item = self.toDict() if item is None else item
        json_string = json.dumps(item, sort_keys=True)
        return json_string

    def pyToJson(self, item=None):
        item = self.toDict() if item is None else item
        json_string = self.jsonEncode(item)
        json_object = json.loads(json_string)
        return json_object

    def toDict(self):
        reasons = self.getReasons()
        assert type(reasons) == str

        return {
            'date': self.date,
            'reasons': reasons,
            'valid': self.valid,

            'syncID': self.syncID,
            'syncHash': self.syncHash,
            'syncStamp': self.syncStamp
        }

    def toDictExtras(self):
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

    def getDayInflationRate(self):
        dayDate = self.getDatetime()
        dayDelta = datetime.timedelta(days=1)
        prevDayDate = dayDate - dayDelta
        birthDate = Datetime(1998, 2, 21)
        inflation = dayDelta / (prevDayDate - birthDate)
        return inflation

    def getSurplus(self, seconds=True):
        return sum([
            slot.surplus * slot.getDuration(seconds=seconds)
            for slot in self.timeSlots
        ])

    def slotFind(self, refslot):
        for timeslot in self.timeSlots:
            if timeslot.stamp == refslot.stamp:
                return timeslot

    def slotTransact(self, newslot, operation):
        refslot = self.slotFind(newslot)

        if operation == QTYPES.MAKE_SLOT:
            assert refslot is None
            self.slotAdd(newslot)
        elif refslot is None:
            print(f'WARNING: REF SLOT NONE')
            return False
        elif operation == QTYPES.EDIT_SLOT:
            assert not newslot.deleted
            refslot.updateToMatch(newslot)
        elif operation == QTYPES.DELETE_SLOT:
            assert newslot.deleted
            self.slotDelete(refslot)
        else:
            raise TypeError(
                f'OPERATION {operation} INVALID'
            )

        return True

    def slotDelete(self, slot, trigger=True):
        self.timeSlots.remove(slot)

        if not trigger:
            return

        for callback in self.callbacks:
            self.resetAllCarries()
            callback(self, slot, QTYPES.DELETE_SLOT)

    def slotAdd(self, slot, trigger=True):
        # print(slot.encode(), self.date)
        assert slot not in self.timeSlots
        assert self.slotCheckUnique(slot)
        self.timeSlots.append(slot)
        slot.addCallback(self.onSlotChange)

        if not trigger:
            return

        for callback in self.callbacks:
            self.resetAllCarries()
            callback(self, slot, QTYPES.MAKE_SLOT)

    def slotCheckUnique(self, refslot):
        for timeslot in self.timeSlots:
            if timeslot.ID is None:
                pass
            elif refslot.ID == timeslot.ID:
                print('POTATO')
                return False

            if timeslot.syncID is None:
                pass
            elif refslot.syncID == timeslot.syncID:
                return False

        return True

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

    def slotSwap(self, slot1, slot2, trigger=True):
        assert slot1 in self.timeSlots
        assert slot2 in self.timeSlots
        ordering1 = slot1.ordering
        ordering2 = slot2.ordering
        slot1.setOrdering(ordering2, trigger=False)
        slot2.setOrdering(ordering1, trigger=False)

        index1 = self.timeSlots.index(slot1)
        index2 = self.timeSlots.index(slot2)
        self.timeSlots[index1] = slot2
        self.timeSlots[index2] = slot1

        if not trigger:
            return

        for callback in self.callbacks:
            self.resetAllCarries()
            slotPair = TimeSlot.SlotPair(slot1, slot2)
            callback(self, slotPair, QTYPES.SWAP_SLOTS)

    def reorder(self, trigger=False):
        needsReorder, prevOrdering = False, -1
        slots, orderMapping = [], {}

        for slot in self.timeSlots:
            assert slot.ordering not in orderMapping
            orderMapping[slot.ordering] = slot
            if prevOrdering >= slot.ordering:
                needsReorder = True

            prevOrdering = slot.ordering

        orderings = sorted(orderMapping.keys())
        if needsReorder:
            for ordering in orderings:
                slots.append(orderMapping[ordering])

            self.timeSlots = slots

        if needsReorder and trigger:
            for callback in self.callbacks:
                callback(self, None, QTYPES.DAY_REORDER)

        return needsReorder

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
            if not slot.saved:
                continue

            if self.isDentalSlot(slot):
                duration += slot.getDuration(seconds=False)

        duration += self.getSlotsHourCount('walk', 'socialised')
        return duration

    def _assignDental(self, sessions):
        #print(self.date, sessions)
        self.dental = copy.deepcopy(sessions)

    def getDebt(self, seconds=True):
        surplus = self.getSurplus()

        if self.debt is None:
            if self.prevDay is not None:
                day, propagateDays = self.prevDay, []

                while (day is not None) and (day.debt is None):
                    # collect all days with unfilled debt
                    propagateDays.append(day)
                    day = day.prevDay
                for day in reversed(propagateDays):
                    # propagate the filling of all debts
                    day.getDebt()

                assert self.prevDay.debt is not None
                prevDebt = self.prevDay.getDebt()
                inflation = 1 + self.getDayInflationRate()
                self.debt = prevDebt * inflation + surplus
            else:
                # first day's debt is surplus
                self.debt = surplus

        assert self.debt is not None
        return self.debt if seconds else self.debt / 3600

    def getDental(self):
        if self.dentalSessions is None:
            session = FrozenDict(_freeze=False)
            session.loadTemplate(self.FLAGS, default=0)
            pattern = re.compile("dental care: ([WBF]{1,5})(?: .*)?$")

            for slot in self.timeSlots:
                if not slot.saved:
                    continue

                regex = pattern.match(slot['name'])
                if regex is None:
                    continue

                matches = regex.groups()
                assert len(matches) == 1
                matches = tuple(matches[0])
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
        #print(self.date, dental)

        for flag in dental:
            if dental[flag] < self.FLAG_DEPLETES[flag]:
                return False

        return True

    def getHours(self):
        return sum([
            slot.getDuration(seconds=False)
            for slot in self.timeSlots
            if slot.saved
        ])

    def getSlotsHourCount(self, *slotNames):
        hours = 0

        for name in slotNames:
            hours += sum([
                slot.getDuration(seconds=False)
                for slot in self.timeSlots
                if slot.name == name and slot.saved
                ])

        return hours

    def getStatus(self):
        return self.valid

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

    def unfake(self):
        assert self.ID is not None
        self.fake = False

    def setfake(self):
        self.ID = None
        self.fake = True

    def getRawValid(self):
        return self.valid

    def unfakeWithID(self, ID):
        self.setID(ID)
        self.unfake()

    def getIsFake(self):
        return self.fake

    def getID(self):
        return self.ID

    def getSlots(self, duration=None, seconds=True):
        if duration is None:
            return [slot for slot in self.timeSlots]
        else:
            return [
                slot for slot in self.timeSlots
                if (slot.getDuration(seconds) == duration)
                ]
