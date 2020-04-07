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

    def __init__(
        self, origin, slotHash, operation, rawdata,
        syncHash=None, syncStamp=None, syncID=None,
        localID=None
    ):
        super().__init__(syncHash, syncStamp, syncID)

        assert type(rawdata) is str
        txdata = json.loads(rawdata)

        if syncHash is True:
            syncHash = slotHash

        self.txdata = txdata

        self.origin = origin
        self.slotHash = slotHash
        self.operation = operation
        self.rawdata = rawdata

        self.syncHash = syncHash
        self.syncStamp = syncStamp
        self.syncID = syncID

        self.localID = localID

    def getTxData(self):
        return copy.deepcopy(self.txdata)

    @staticmethod
    def getHash(*args, length=32):
        m = hashlib.shake_128()
        for arg in args:
            encoded_arg = str(arg).encode()
            m.update(encoded_arg)

        return m.hexdigest(length)

    @property
    def SLOT_TXS(self):
        return (
            QTYPES.MAKE_SLOT, QTYPES.DELETE_SLOT,
            QTYPES.EDIT_SLOT
        )

    def verifyHash(self):
        op = self.operation

        if op == QTYPES.DAY_EDIT:
            day = Day(**self.txdata)
            dayHash = day.getHash(header=op)
            assert dayHash == self.slotHash

        elif op == QTYPES.SWAP_SLOTS:
            """
            {'slot1': {'name': 'ALGTR: OHLCV discrepency',
            'duration': 3600, 'surplus': 1, 'ordering': 1578502622,
            'stamp': 1578504183, 'deleted': False, 'syncID': None},
            'slot2': {'name': 'pyTracker: connection ping backend',
            'duration': 1501, 'surplus': 1, 'ordering': 1578504183,
            'stamp': 1578502622, 'deleted': False, 'syncID': None}}
            """
            slot1 = TimeSlot(tieToParent=False, **self.txdata['slot1'])
            slot2 = TimeSlot(tieToParent=False, **self.txdata['slot2'])
            swaphash = TimeSlot.getSwapHash(slot1, slot2, op)
            assert swaphash == self.slotHash

        elif op in self.SLOT_TXS:
            slot = TimeSlot(tieToParent=False, **self.txdata)
            slotHash = slot.getHash(header=op)
            assert slotHash == self.slotHash

        else:
            raise NotImplementedError

    def getSyncHashFromPrev(self, prevHash, verify=True):
        assert not verify or self.verifyHash()
        assert self.syncID is not None

        return self.getHash(
            prevHash, self.syncID, self.slotHash
        )

    def setSyncHashFromPrev(self, prevHash=0):
        assert self.syncHash is not None
        self.syncHash = self.getSyncHashFromPrev(prevHash)
        return self.syncHash

    @overrides
    def toHashableDict(self):
        return mTypes.Dict(
            origin=self.origin,
            slotHash=self.slotHash,
            operation=self.operation,
            rawdata=self.rawdata
        )

    def toDict(self):
        rawData = self.toHashableDict()
        rawData.extend(self.toSyncDict())
        return rawData

    def toExtraDict(self):
        rawData = self.toDict()
        rawData.extend(dict(
            localID=self.localID
        ))

        return rawData

    def __eq__(self, other):
        return self.toDict() == other.toDict()
