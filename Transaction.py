import time
import CmdTypes
import TimeDay
import TimeSlot
import hashlib
import json
import copy

import Hashable
import mTypes

from overrides import overrides

QTYPES = CmdTypes.CmdTypes
TimeSlot = TimeSlot.TimeSlot
Day = TimeDay.Day


class Transaction(Hashable.Hashable):
    GENESIS_HASH = '0'
    SLOT_TXS = (
        QTYPES.MAKE_SLOT, QTYPES.DELETE_SLOT,
        QTYPES.EDIT_SLOT
    )

    def __init__(
        self, origin, slotHash, operation, localID, cstamp,
        rawdata=None, syncHash=None, syncStamp=None,
        syncID=None, txdata=None, ID=None
    ):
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

        self.cstamp = cstamp
        self.origin = origin
        self.slotHash = slotHash
        self.operation = operation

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

    def buildSwapHash(self):
        op = self.operation
        assert op == QTYPES.SWAP_SLOTS
        slot1 = TimeSlot(tieToParent=False, **self.txdata['slot1'])
        slot2 = TimeSlot(tieToParent=False, **self.txdata['slot2'])
        reverse = False

        if slot1.stamp != self.cstamp:
            assert slot2.stamp == self.cstamp
            slot1, slot2 = slot2, slot1
            reverse = True

        swapHash = TimeSlot.getSwapHash(slot1, slot2, op)
        return swapHash, reverse

    def buildItemHash(self):
        op = self.operation

        if op == QTYPES.DAY_EDIT:
            day = Day(**self.txdata)
            dayHash = day.getHash(header=op)
            return dayHash

        elif op == QTYPES.SWAP_SLOTS:
            swapHash, reverse = self.buildSwapHash()
            return swapHash

        elif op in self.SLOT_TXS:
            slot = TimeSlot(tieToParent=False, **self.txdata)
            slotHash = slot.getHash(header=op)
            return slotHash

        else:
            raise NotImplemented

    def isValidHash(self):
        computed = self.buildItemHash()
        return computed == self.slotHash

    def getSyncHashFromPrev(self, prevHash, verify=True):
        assert not verify or self.isValidHash()
        assert self.syncID is not None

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
            cstamp=self.cstamp,
            origin=self.origin,
            slotHash=self.slotHash,
            operation=self.operation,
            rawdata=self.rawdata,
            localID=self.localID
        )

    def toDict(self):
        rawData = self.toHashableDict()
        rawData.extend(self.toSyncDict())
        rawData.extend(dict(ID=self.ID))
        return rawData

    def toExtraDict(self):
        data = self.toDict()
        return data

    def __eq__(self, other):
        if isinstance(other, self.__class__):
            return self.toHashableDict() == other.toHashableDict()
        else:
            return False
