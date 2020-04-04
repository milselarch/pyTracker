import time
import CmdTypes
import TimeDay
import TimeSlot
import hashlib
import json
import copy
import ast

QTYPES = CmdTypes.CmdTypes
TimeSlot = TimeSlot.TimeSlot
Day = TimeDay.Day


class Transaction(object):
    GENESIS_HASH = '0'

    def __init__(
        self, origin, slotHash, operation, rawdata,
        syncHash=None, syncStamp=None, syncID=None,
        localID=None
    ):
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
    def stampNow():
        timenow = int(time.time() * 1000)
        return timenow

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

    def getSyncHashFromPrev(self, prevHash):
        op = self.operation

        if op == QTYPES.SWAP_SLOTS:
            """
            {'slot1': {'name': 'ALGTR: investigate OHLCV discrepency',
            'duration': 3600, 'surplus': 1, 'ordering': 1578502622,
            'stamp': 1578504183, 'deleted': False, 'syncID': None},
            'slot2': {'name': 'pyTracker: connection ping backend',
            'duration': 1501, 'surplus': 1, 'ordering': 1578504183,
            'stamp': 1578502622, 'deleted': False, 'syncID': None}}
            """
            slot1 = TimeSlot(**self.rawdata['slot1'])
            slot2 = TimeSlot(**self.rawdata['slot2'])
            swaphash = TimeSlot.getSwapHash(slot1, slot2, op)
            assert swaphash == self.slotHash

        elif op == QTYPES.DAY_EDIT:
            day = Day(**self.rawdata)
            dayHash = day.getHash(header=op)
            assert dayHash == self.slotHash

        elif op in self.SLOT_TXS:
            slot = TimeSlot(**self.rawdata)
            slotHash = slot.getHash(header=op)
            assert slotHash == self.slotHash

        else:
            raise NotImplementedError

        assert self.syncID is not None
        return self.getHash(
            prevHash, self.syncID, self.slotHash
        )

    def syncInfoFilled(self):
        return (
            (self.syncID is not None) and
            (self.syncStamp is not None) and
            (self.syncHash is not None)
        )

    def setSyncHashFromPrev(self, prevHash=0):
        assert self.syncHash is not None
        self.syncHash = self.getSyncHashFromPrev(prevHash)
        return self.syncHash

    def setSyncHash(self, syncHash):
        self.syncHash = syncHash

    def setSyncID(self, syncID):
        self.syncID = syncID

    def setSyncStamp(self, syncStamp=None):
        if syncStamp is None:
            syncStamp = self.stampNow()

        assert self.syncStamp is None
        self.syncStamp = syncStamp

    def fillSyncInfo(self, syncID, syncHash, syncStamp=None):
        self.setSyncID(syncID)
        self.setSyncStamp(syncStamp)
        self.setSyncHash(syncHash)

    def toDict(self):
        return {
            'origin': self.origin,
            'slotHash': self.slotHash,
            'operation': self.operation,
            'rawdata': self.rawdata,
            'syncHash': self.syncHash,
            'syncStamp': self.syncStamp,
            'syncID': self.syncID
        }

    def toExtraDict(self):
        data = self.toDict()
        data.update({
            'localID': self.localID
        })

        return data

    def __eq__(self, other):
        return self.toDict() == other.toDict()
