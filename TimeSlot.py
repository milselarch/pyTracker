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
Datetime = datetime.datetime


class TimeSlot(object):
    def __init__(
        self, parentDay=None, name='', duration=0, surplus=0,
        epochDays=None, ID=None, ordering=None, stamp=None,
        durationAsHours=False, tieToParent=True,
        deleted=False, syncID=None, syncHash=None,
        syncStamp=None, saved=True, slotHash=None
    ):
        if durationAsHours:
            duration *= 3600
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

        self.callbacks = []
        self.day = None

        self.saved = saved

        self.name = name
        self.duration = duration
        self.epochDays = epochDays
        self.surplus = surplus
        self.ordering = ordering
        self.deleted = deleted
        self.stamp = stamp
        self.ID = ID

        self.syncID = syncID
        self.syncHash = syncHash,
        self.syncStamp = syncStamp

        self.slotHash = slotHash

        self.bound = False
        if tieToParent:
            self.bind(parentDay)

    def save(self, trigger=True):
        if not self.saved:
            self.saved = True
        else:
            trigger = False

        if trigger:
            self.triggerCallback('save')

    def setID(self, ID):
        assert self.ID is None
        assert type(ID) is int
        self.ID = ID

    def desync(self, desync=True):
        if desync:
            self.syncStamp = None
            self.syncHash = None
            self.syncID = None

    def sync(self, syncID, syncHash, syncStamp):
        same = (
            syncID == self.syncID,
            syncHash == self.syncHash,
            syncStamp == self.syncStamp
        )

        if not same:
            self.syncID = syncID
            self.syncHash = syncHash
            self.syncStamp = syncStamp

    def updateToMatch(self, slot):
        assert slot.stamp == self.stamp
        assert slot.epochDays == self.epochDays
        assert slot.deleted == self.deleted

        self.setName(slot.name)
        self.setDuration(slot.duration)
        self.setSurplus(slot.surplus)
        self.setOrdering(slot.ordering)

        self.sync(slot.syncID, slot.syncHash, slot.syncStamp)

    def bind(self, day=None):
        assert not self.bound
        assert not self.deleted

        if day is None:
            day = self.day
            assert day is not None
        else:
            self.day = day

        self.day.slotAdd(self)
        self.bound = True

    def toDict(self):
        return {
            'stamp': self.stamp,

            'name': self.name,
            'epochDays': self.epochDays,
            'duration': self.duration,
            'surplus': self.surplus,
            'ordering': self.ordering,
            'deleted': self.deleted,

            'syncID': self.syncID,
            'syncHash': self.syncHash,
            'syncStamp': self.syncStamp
        }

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

    def getSwapEncode(self, slot1, slot2):
        return self.jsonEncode({
            'slot1': slot1.toDict(),
            'slot2': slot2.toDict()
        }).encode()

    def getSwapHash(self, slot1, slot2, header=""):
        encoding = self.getSwapEncode(slot1, slot2)
        return encoding, self.getHash(
            header=header, data=encoding
        )

    def getUUID(self):
        return f'{self.ID}-{self.getHash()}'

    def getHash(self, header="", data=None):
        if data is None:
            strdata = self.encode()
            strdata = strdata.encode()
        else:
            strdata = data

        m = hashlib.shake_128()
        encoded_header = str(header).encode()
        m.update(encoded_header)
        m.update(strdata)
        return m.hexdigest(32)

    def setName(self, name, trigger=True):
        if name != self.name:
            self.name = name
        else:
            trigger = False

        if trigger:
            self.triggerCallback('name')

    def setDuration(self, duration, trigger=True):
        if duration != self.duration:
            self.duration = duration
        else:
            trigger = False

        if trigger:
            self.triggerCallback('duration')

    def setSurplus(self, surplus, trigger=True):
        if surplus != self.surplus:
            self.surplus = surplus
        else:
            trigger = False

        if trigger:
            self.triggerCallback('surplus')

    def setOrdering(self, ordering, trigger=True):
        if ordering != self.ordering:
            self.ordering = ordering
        else:
            trigger = False

        if trigger:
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

    def isDental(self, name=None):
        if name is None:
            name = self.name

        return self.day.isDentalName(name)


class SlotPair(object):
    def __init__(self, slot1, slot2):
        self.slot1 = slot1
        self.slot2 = slot2
