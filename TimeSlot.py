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
import re

conf = config.config()

QTYPES = CmdTypes.CmdTypes

import dateutil.parser as dparser
import datetime

Datetime = datetime.datetime


class TimeSlot(object):
    def __init__(
        self, parentDay=None, name='', duration=0, surplus=0,
        epochDays=None, ID=None, ordering=None, stamp=None,
        durationAsHours=False, tieToParent=True,
        deleted=False, syncID=None, syncHash=None,
        syncStamp=None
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

        self.name = name
        self.duration = duration
        self.epochDays = epochDays
        self.surplus = surplus
        self.surplus = surplus
        self.ordering = ordering
        self.deleted = deleted
        self.stamp = stamp
        self.ID = ID

        self.syncID = syncID
        self.syncHash = syncHash,
        self.syncStamp = syncStamp

        self.bound = False

        if tieToParent:
            self.bind(parentDay)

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
            'name': self.name,
            'epochDays': self.epochDays,
            'duration': self.duration,
            'surplus': self.surplus,
            'ordering': self.ordering,
            'stamp': self.stamp,
            'deleted': self.deleted,
            'syncID': self.syncID
        }

    def encode(self):
        return str(self.toDict())

    def getSwapEncode(self, slot1, slot2):
        return str({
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

    def setOrdering(self, ordering, trigger=True):
        self.ordering = ordering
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
        self.day.remove(self.ID)
        self.deleted = True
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