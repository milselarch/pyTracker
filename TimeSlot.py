import datetime
import hashlib
import CmdTypes
import config

import traceback
import functools
import Hashable
import mTypes

from overrides import overrides

QTYPES = CmdTypes.CmdTypes
Datetime = datetime.datetime

TRIGGER_TYPES = mTypes.Enum(
    'NAME', 'DURATION', 'SURPLUS', 'ORDERING',
    'SAVE', 'SWAP', 'SET_INFO'
)


class TimeSlot(Hashable.Hashable):
    TRIGGER_TYPES = TRIGGER_TYPES

    def __init__(
        self, parentDay=None, name='', duration=0, surplus=0,
        epochDays=None, ID=None, ordering=None, stamp=None,
        durationAsHours=False, tieToParent=False,
        deleted=False, syncID=None, syncHash=None,
        syncStamp=None, saved=True, slotHash=None,
        origin=None, trace=False, localID=None,
        passTrace=True
    ):
        super().__init__(syncID, syncHash, syncStamp)

        if self.syncInfoFilled():
            assert localID is not None
            assert origin is not None

        duration *= 3600 if durationAsHours else 1
        duration = int(duration)

        if epochDays is None and parentDay is not None:
            epochDays = parentDay.getEpochDays()
        elif epochDays is True:
            dtnow = Datetime.now()
            start = Datetime(1970, 1, 1)
            epochDays = (dtnow - start).days

        deleted = bool(deleted)
        assert not tieToParent or parentDay.validate(self)
        assert ID is None or type(ID) == int
        assert epochDays is not None
        assert len(name) > 0

        if stamp is True:
            stamp = self.stampNow()
        if ordering is True:
            ordering = stamp

        if ordering is not None:
            ordering = int(ordering)
        else:
            assert stamp is not None
            ordering = stamp

        self.callbacks = []
        self.day = None

        self.trace = None
        self.enableTrace(trace)
        self.passTrace = passTrace
        self._saved = saved

        self.name = name
        self.duration = duration
        self.epochDays = epochDays
        self.surplus = surplus
        self.ordering = ordering
        self.deleted = deleted
        self.stamp = stamp
        self.ID = ID

        self.localID = localID

        self.slotHash = slotHash
        self.origin = origin

        self.bound = False
        if tieToParent:
            self.bind(parentDay)

    def hasDay(self):
        return self.day is not None

    def enableTrace(self, trace=True, passTrace=None):
        if trace is None:
            return

        trace = mTypes.randstr(16) if trace is True else trace
        if trace is not None:
            self.trace = trace
        if passTrace is not None:
            self.passTrace = passTrace

    @property
    def saved(self):
        return self._saved

    def save(self, trigger=True):
        # traceback.print_exc()
        print(f'SAVE SLOT {self}')

        if not self.saved:
            self._saved = True
        else:
            trigger = False

        self.trigger(TRIGGER_TYPES.SAVE, trigger)

    def setID(self, ID, check=True):
        assert not check or self.ID is None
        assert type(ID) is int
        self.ID = ID

    def setLocalID(self, localID):
        assert self.localID is None
        assert type(localID) is int
        self.localID = localID

    def hasID(self):
        assert type(self.ID) is int or self.ID is None
        return self.ID is not None

    def getID(self):
        assert type(self.ID) is int or self.ID is None
        return self.ID

    def setStamp(self, stamp, check=True):
        prevStamp = self.stamp
        if stamp is True:
            stamp = self.stampNow()

        assert not check or self.stamp is None
        assert not check or type(stamp) is int
        self.stamp = stamp

        if self.day is not None and type(stamp) is int:
            self.onSlotStampUpdate(stamp, prevStamp)

    def onSlotStampUpdate(self, stamp=None, prevStamp=None):
        stamp = self.stamp if stamp is None else stamp
        if self.day is not None:
            self.day.onSlotStampUpdate(
                stamp, prevStamp, self
            )

    def updateToMatch(self, slot):
        assert slot.stamp == self.stamp
        assert slot.epochDays == self.epochDays
        assert slot.deleted == self.deleted

        self.setName(slot.name)
        self.setDuration(slot.duration)
        self.setSurplus(slot.surplus)
        self.setOrdering(slot.ordering)

        self.sync(slot.syncID, slot.syncHash, slot.syncStamp)

    def bind(self, day=None, slotAdd=True):
        assert not self.bound
        assert not self.deleted

        if day is None:
            day = self.day
            assert day is not None
        else:
            self.day = day

        if slotAdd:
            self.day.slotAdd(self)

        self.bound = True

    def _encode(self):
        return str(self.toDict())

    @overrides
    def toHashableDict(self):
        return mTypes.Dict(
            name=self.name,
            stamp=self.stamp,
            surplus=self.surplus,
            ordering=self.ordering,
            epochDays=self.epochDays,
            duration=self.duration,
            deleted=self.deleted,
            localID=self.localID,
            origin=self.origin
        )

    def toDict(self):
        rawData = self.toHashableDict()
        rawData.extend(self.toSyncDict())
        rawData.extend(dict(ID=self.ID))

        if not self.saved:
            rawData.extend(dict(saved=False))
        if self.passTrace and self.trace:
            rawData.extend(dict(trace=True))

        return rawData

    def toExtraDict(self):
        rawData = self.toDict()
        if self.passTrace:
            rawData['trace'] = self.trace

        return rawData

    def __repr__(self):
        args = self.toExtraDict()
        data = ', '.join([
            f'{key}={repr(args[key])}'
            for key in args
        ])

        name = self.__class__.__name__
        return f'{name}({data})'

    def copy(self):
        cls = self.__class__
        copy = cls(**self.toDict())
        return copy

    def getUUID(self):
        return f'{self.ID}-{self.getHash()}'

    @classmethod
    def _getHash(cls, header, data):
        m = hashlib.shake_128()
        encoded_header = str(header).encode()
        m.update(encoded_header)
        m.update(data)
        return m.hexdigest(32)

    def getHash(self, header="", data=None):
        if data is None:
            strdata = self.encode()
            strdata = strdata.encode()
        else:
            strdata = data

        return self._getHash(header, strdata)

    @classmethod
    def swapInfo(cls, slot1, slot2, trigger=True):
        cslot1, cslot2 = slot1.copy(), slot2.copy()
        changed = slot1.setInfo(cslot2, trigger=False)
        changed |= slot2.setInfo(cslot1, trigger=False)

        trigger &= changed
        slot1.trigger(TRIGGER_TYPES.SWAP, trigger)
        return changed

    def setInfo(self, slot, trigger=True):
        changes = [
            self.setName(slot.name, trigger=False),
            self.setSurplus(slot.surplus, trigger=False),
            self.setDuration(slot.duration, trigger=False)
        ]

        changed = functools.reduce(
            lambda a, b: a or b, changes
        )

        trigger &= changed
        self.trigger(TRIGGER_TYPES.SET_INFO, trigger)
        return changed

    def setName(self, name, trigger=True):
        changed = False
        if name != self.name:
            self.name = name
            changed = True

        trigger &= changed
        self.trigger(TRIGGER_TYPES.NAME, trigger)
        return changed

    def setDuration(self, duration, trigger=True):
        duration = int(duration)

        changed = False
        if duration != self.duration:
            self.duration = duration
            changed = True

        trigger &= changed
        self.trigger(TRIGGER_TYPES.DURATION, trigger)
        return changed

    def setSurplus(self, surplus, trigger=True):
        changed = False
        if surplus != self.surplus:
            self.surplus = surplus
            changed = True

        trigger &= changed
        self.trigger(TRIGGER_TYPES.SURPLUS, trigger)
        return changed

    def setOrdering(self, ordering, trigger=True):
        ordering = int(ordering)
        prevOrdering = self.ordering

        changed = False
        if ordering != prevOrdering:
            self.ordering = ordering
            changed = True

        trigger &= changed
        self.trigger(TRIGGER_TYPES.ORDERING, trigger)
        if self.day is not None:
            self.onSlotOrderUpdate(ordering, prevOrdering)

        return changed

    def onSlotOrderUpdate(self, ordering=None, prevOrdering=None):
        ordering = self.ordering if ordering is None else ordering
        if self.day is not None:
            self.day.onSlotOrderUpdate(
                ordering, prevOrdering, self
            )

    def trigger(self, *args, **kwargs):
        return self.triggerCallback(*args, **kwargs)

    def triggerCallback(self, itemName, trigger=True):
        if not trigger:
            return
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
        self.deleted = True
        self.day.slotDelete(self, trigger=True)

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

    def setOrigin(self, origin):
        assert self.origin is None
        self.origin = origin

    def isDental(self, name=None):
        if name is None:
            name = self.name

        return self.day.isDentalName(name)

