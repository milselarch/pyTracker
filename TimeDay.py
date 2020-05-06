import copy
import threading
import datetime
import hashlib
import sqlite3
import time
import json
import re

import CmdTypes
import Hashable
import TimeSlot
import mTypes

from overrides import overrides

from mTypes import FrozenDict

QTYPES = CmdTypes.CmdTypes
Datetime = datetime.datetime


class Day(Hashable.Hashable):
    RECORDS = {}
    FLAGS = mTypes.Enum('B', 'W', 'F')
    FLAG_DEPLETES = {FLAGS.B: 2, FLAGS.W: 2, FLAGS.F: 1}
    DEFAULT_DAY_STATUS = 'F'

    def __init__(
        self, date, reasons, stamp, valid=None,
        debt=None, fake=True, editable=False, ID=None,
        timeSlots=None, asEpochDays=False, syncID=None,
        syncHash=None, syncStamp=None, origin=None,
        history=None
    ):
        super().__init__(syncID, syncHash, syncStamp)
        # print("FFS", fake, editable)

        if not fake:
            assert type(ID) == int
        else:
            assert ID is None

        if stamp is True:
            self.stamp = self.stampNow()
        elif stamp is not None:
            self.stamp = int(stamp)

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
            datestr = self.toDatestring(epochDays)
        else:
            assert type(date) == int
            self.epochDays = date
            datestr = self.toDatestring(date)

        self.ID = ID
        self.date = datestr
        self.editable = editable
        self.timeSlots = timeSlots
        self.reasons = reasons
        self.valid = valid
        self.fake = fake

        self.callbacks = []
        self.history = history
        self.dentalSessions = None

        self.nextDay = None
        self.prevDay = None
        self.origin = origin

        self.debt = debt
        self.dental = None

        # assert self.getEpochDays() == self.epochDays
        # print(date,self.getValid())

        """
        pattern = re.compile("([0-9]+)-([0-9]+)-([0-9]+)")
        groups = pattern.match(date).groups()
        dd, mm, yy = [int(value) for value in groups]
        self.datetime = datetime.datetime(yy, mm, dd)
        type(self).RECORDS[self.datetime] = self
        """

    def setID(self, ID, check=True):
        if self.ID == ID:
            return

        assert not check or (self.ID is None)
        assert type(ID) == int
        self.ID = ID

    def hasID(self):
        assert type(self.ID) is int or self.ID is None
        return self.ID is not None

    def getID(self):
        assert type(self.ID) is int or self.ID is None
        return self.ID

    def __len__(self):
        return len(self.timeSlots)

    def isDefault(self):
        isDefault = (
            (self.getReasons() == "") and
            (self.valid == self.__class__.DEFAULT_DAY_STATUS)
        )

        """
        print([
            self.getReasons(), self.valid,
            self.__class__.DEFAULT_DAY_STATUS, isDefault
        ])
        """

        return isDefault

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

    def removeByID(self, ID, trigger=True):
        assert ID is not None
        for slot in self.timeSlots:
            if slot.ID != ID:
                continue

            self.slotDelete(
                ID, trigger=trigger
            )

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
        return self.stamp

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

    @overrides
    def toHashableDict(self):
        reasons = self.getReasons()
        assert type(reasons) == str

        return mTypes.Dict(
            date=self.date,
            reasons=reasons,
            valid=self.valid,
            stamp=self.stamp
        )

    def reset(self):
        self.setReasons([])
        self.setValid(self.DEFAULT_DAY_STATUS)

        self.desync()
        self.resetAllCarries()

    def match(self, newDay):
        assert self.date == newDay.date
        self.setReasons(newDay.reasons)
        self.setValid(newDay.valid)
        self.stamp = newDay.stamp

        self.setSyncData(newDay, enforce=False)
        self.debt = newDay.debt
        self.fake = newDay.fake
        self.editable = newDay.editable
        self.ID = newDay.ID

    def toDict(self):
        reasons = self.getReasons()
        assert type(reasons) == str

        rawData = self.toHashableDict()
        rawData.extend(self.toSyncDict())
        return rawData

    def toExtraDict(self):
        rawData = self.toDict()
        rawData.extend(dict(
            ID=self.ID,
            timeSlots=self.timeSlots,
            debt=self.getDebt()
        ))

        return rawData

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

    def slotTransact(self, newslot, operation, check=True):
        refslot = self.slotFind(newslot)
        transacted = refslot is not None

        if refslot is None:
            if operation == QTYPES.MAKE_SLOT:
                self.slotAdd(newslot, reorder=True)
            elif operation != QTYPES.DELETE_SLOT:
                print(f'WARNING: REF SLOT NONE')
                transacted = False

            return transacted, refslot

        assert refslot.ID is not None
        if operation == QTYPES.MAKE_SLOT:
            transacted = False
        elif operation == QTYPES.EDIT_SLOT:
            assert not newslot.deleted
            refslot.updateToMatch(newslot)
        elif operation == QTYPES.DELETE_SLOT:
            assert not check or newslot.deleted
            self.slotDelete(refslot)
        else:
            raise TypeError(
                f'OPERATION {operation} INVALID'
            )

        return transacted, refslot

    def slotDelete(self, slot, trigger=True):
        self.timeSlots.remove(slot)
        self.onSlotOrderUpdate(
            ordering=None, prevOrdering=slot.ordering,
            slot=slot
        )
        self.onSlotStampUpdate(
            stamp=None, prevStamp=slot.stamp,
            slot=slot
        )

        if not trigger:
            return

        for callback in self.callbacks:
            self.resetAllCarries()
            callback(self, slot, QTYPES.DELETE_SLOT)

    def slotAdd(self, slot, trigger=True, reorder=True):
        # print(slot.encode(), self.date)
        assert slot is not None
        assert slot not in self.timeSlots
        assert self.slotCheckUnique(slot)
        self.timeSlots.append(slot)

        if reorder and self.editable:
            self.reorder(trigger=False)

        slot.addCallback(self.onSlotChange)
        if not slot.hasDay():
            slot.bind(self, slotAdd=False)

        self.onSlotOrderUpdate(
            slot.ordering, None, slot
        )
        self.onSlotStampUpdate(
            slot.stamp, None, slot
        )

        if not trigger:
            return

        for callback in self.callbacks:
            self.resetAllCarries()
            callback(self, slot, QTYPES.MAKE_SLOT)

    def onSlotOrderUpdate(self, ordering, prevOrdering, slot):
        if self.history is not None:
            self.history.onSlotOrderUpdate(
                ordering, prevOrdering, slot
            )

    def onSlotStampUpdate(self, stamp, prevStamp, slot):
        if self.history is not None:
            self.history.onSlotStampUpdate(
                stamp, prevStamp, slot
            )

    def setHistory(self, history):
        self.history = history
        for slot in self.timeSlots:
            slot.onSlotOrderUpdate()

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

    def resetCarries(self, smart=True):
        self.dentalSessions = None
        isAlreadyNone = self.debt is None
        self.debt = None
        return isAlreadyNone

    def resetAllCarries(self, smart=True):
        day = self

        while day is not None:
            if day.resetCarries() and smart:
                break

            day = day.nextDay

    def onSlotChange(self, slot, changeType):
        for callback in self.callbacks:
            self.resetAllCarries()
            callback(self, slot, changeType)

    def reorder(self, trigger=False):
        needsReorder, prevOrdering = False, -1
        slots, orderMapping = [], {}

        for slot in self.timeSlots:
            assert slot.ordering not in orderMapping
            assert not (slot.ordering is None)
            assert slot is not None

            orderMapping[slot.ordering] = slot
            if prevOrdering >= slot.ordering:
                needsReorder = True

            prevOrdering = slot.ordering

        orderings = sorted(orderMapping.keys())
        if needsReorder:
            for ordering in orderings:
                slots.append(orderMapping[ordering])

            self.timeSlots = slots

        trigger = needsReorder and trigger
        self.triggerCallback(QTYPES.DAY_REORDER, trigger=trigger)
        return needsReorder

    def setValid(self, valid):
        self.valid = valid

    def updateToMatch(self, newDay, trigger=True):
        self.setComments(newDay.getComments())
        self.setValid(newDay.valid)
        self.triggerCallback(QTYPES.DAY_EDIT, trigger)

    def triggerCallback(self, command, slot=None, trigger=True):
        if not trigger:
            return

        for callback in self.callbacks:
            callback(self, slot, command)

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

    def setOrigin(self, origin):
        assert self.origin is None
        self.origin = origin

    def getSlots(self, duration=None, seconds=True):
        if duration is None:
            return [slot for slot in self.timeSlots]
        else:
            return [
                slot for slot in self.timeSlots
                if (slot.getDuration(seconds) == duration)
                ]
