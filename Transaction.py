import time
import CmdTypes
import TimeDay
import TimeSlot
import hashlib
import traceback
import json
import copy

import Hashable
import mTypes

from overrides import overrides

QTYPES = CmdTypes.CmdTypes
TimeSlot = TimeSlot.TimeSlot
Day = TimeDay.Day


class Transaction(Hashable.Hashable):
    CURRENT_DEVICE = None
    GENESIS_HASH = '0'
    SLOT_TXS = (
        QTYPES.MAKE_SLOT, QTYPES.DELETE_SLOT,
        QTYPES.EDIT_SLOT
    )

    def __init__(
        self, origin, slotHash, operation, localID,
        rawdata=None, syncHash=None, syncStamp=None,
        syncID=None, txdata=None, ID=None, stamp=None
    ):
        """
        :param origin: device that tx originates from
        :param slotHash: hash of slot / day and tx operation
        :param operation: operation used to hash slot / day with
        :param localID: ID of slot / day in device it was created
        :param rawdata: json encoded representation of slot / day
        :param syncHash: server hash of tx
        :param syncStamp: server stamp of tx
        :param syncID: server ID of tx
        :param txdata: parsed data of tx as a dictionary
        :param ID: local transaction ID
        :param stamp: creation stamp of transaction
        """
        super().__init__(syncID, syncHash, syncStamp)
        assert localID is not None
        self._rawdata = None

        if type(rawdata) is bytes:
            rawdata = rawdata.decode('utf-8')

        if txdata is None:
            assert rawdata is not None
            # assert type(rawdata) is str
            self.txdata = json.loads(rawdata)
        else:
            assert rawdata is None
            self.txdata = txdata

        if syncHash is True:
            raise TypeError

        self.origin = origin
        self.slotHash = slotHash
        self.operation = operation

        self.stamp = stamp
        self.localID = localID
        self.ID = ID

    @property
    def rawdata(self):
        if self._rawdata is None:
            self._rawdata = self.getRawData()

        return self._rawdata

    def hasID(self):
        return self.ID is not None

    def getRawData(self):
        return json.dumps(self.txdata, sort_keys=True)

    def getTxData(self):
        return copy.deepcopy(self.txdata)

    @staticmethod
    def getHash(*args, length=32):
        m = hashlib.shake_128()
        for arg in args:
            encoded_arg = str(arg).encode()
            m.update(encoded_arg)

        return m.hexdigest(length)

    def makeItem(self, enforce=False):
        syncedTx = self.syncInfoFilled()
        itemType = self.getItemType()
        item = None

        if itemType == QTYPES.DAY:
            item = Day(**self.txdata)
        elif itemType == QTYPES.TIMESLOT:
            item = TimeSlot(**self.txdata)

        origin = type(self).CURRENT_DEVICE
        if (origin is None) or (origin == self.origin):
            item.setID(self.localID)

        item.setSyncData(self, enforce=enforce)
        # item.setOrigin(self.origin)
        assert item.syncInfoFilled() or not syncedTx
        assert item is not None
        return item

    def getItemType(self):
        if self.operation == QTYPES.DAY_EDIT:
            return QTYPES.DAY
        elif self.operation in self.SLOT_TXS:
            return QTYPES.TIMESLOT
        else:
            raise NotImplemented

    def buildItemHash(self):
        itemType = self.getItemType()

        if itemType == QTYPES.DAY:
            day = Day(**self.txdata)
            dayHash = day.getHash(header=self.operation)
            return dayHash

        elif itemType == QTYPES.TIMESLOT:
            slot = TimeSlot(tieToParent=False, **self.txdata)
            slotHash = slot.getHash(header=self.operation)
            return slotHash

        else:
            raise NotImplemented

    def isValidHash(self):
        computed = self.buildItemHash()
        return computed == self.slotHash

    def getSyncHashFromPrev(self, prevHash, verify=True):
        try:
            assert not verify or self.isValidHash()
            assert self.syncID is not None
        except AssertionError as e:
            print(f'BAD HASH {self} {self.slotHash}')
            traceback.print_stack()
            raise e

        return self.getHash(
            prevHash, self.syncID, self.slotHash
        )

    def setSyncHashFromPrev(self, prevHash=0):
        assert self.syncHash is not None
        self.setSyncHash(self.getSyncHashFromPrev(prevHash))
        return self.syncHash

    def makeSyncInfo(self, syncID, prevHash, syncStamp=None):
        assert not self.syncInfoFilled()
        self.setSyncStamp(syncStamp)
        self.setSyncID(syncID)

        syncHash = self.getSyncHashFromPrev(prevHash)
        self.setSyncHash(syncHash)

    @overrides
    def toHashableDict(self):
        return mTypes.Dict(
            origin=self.origin,
            slotHash=self.slotHash,
            operation=self.operation,
            rawdata=self.rawdata,
            localID=self.localID
        )

    def toBaseDict(self):
        return mTypes.Dict(
            origin=self.origin,
            operation=self.operation,
            rawdata=self.rawdata
        )

    def toDict(self):
        rawData = self.toHashableDict()
        rawData.extend(self.toSyncDict())
        rawData.extend(dict(ID=self.ID, stamp=self.stamp))
        return rawData

    def toExtraDict(self):
        data = self.toDict()
        return data

    def matches(self, other):
        if isinstance(other, self.__class__):
            return self.toBaseDict() == other.toBaseDict()
        else:
            return False

    def __eq__(self, other):
        if isinstance(other, self.__class__):
            return self.toHashableDict() == other.toHashableDict()
        else:
            return False
