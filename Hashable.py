import time
import json

import mTypes


class Hashable(object):
    LAST_STAMP = None

    def __init__(self, syncID=None, syncHash=None, syncStamp=None):
        if syncStamp is not None:
            syncStamp = int(syncStamp)
        if syncID is not None:
            syncID = int(syncID)

        self._syncHash = syncHash
        self._syncStamp = syncStamp
        self._syncID = syncID

    def toHashableDict(self):
        raise NotImplemented

    def toSyncDict(self):
        return mTypes.Dict(
            syncID=self._syncID,
            syncHash=self._syncHash,
            syncStamp=self._syncStamp
        )

    def setSyncData(self, syncData, enforce=True):
        if isinstance(syncData, Hashable):
            assert (
                syncData.syncInfoFilled() or
                not enforce
            )

            result = self.sync(
                syncID=syncData._syncID,
                syncHash=syncData._syncHash,
                syncStamp=syncData._syncStamp
            )
        else:
            result = self.sync(**syncData)

        assert not enforce or self.syncInfoFilled()
        return result

    def desync(self, desync=True):
        if desync:
            self._syncStamp = None
            self._syncHash = None
            self._syncID = None

    def sync(self, syncID, syncHash, syncStamp):
        same = (
            (syncID == self._syncID) or
            (syncHash == self._syncHash) or
            (syncStamp == self._syncStamp)
        )

        if not same:
            self._syncID = syncID
            self._syncHash = syncHash
            self._syncStamp = syncStamp

        return same

    def encode(self):
        return self.jsonEncode()

    @classmethod
    def _jsonEncode(cls, item):
        return json.dumps(item, sort_keys=True)

    def jsonEncode(self, item=None):
        item = self.toHashableDict() if item is None else item
        json_string = self._jsonEncode(item)
        return json_string

    def pyToJson(self, item=None):
        item = self.toHashableDict() if item is None else item
        json_string = self.jsonEncode(item)
        json_object = json.loads(json_string)
        return json_object

    @classmethod
    def stampNow(
        cls, delay:bool = False, virtual: bool = True
    ) -> int:
        if delay:
            time.sleep(0.001)

        timenow = int(time.time() * 1000)

        if cls.LAST_STAMP is None:
            cls.LAST_STAMP = timenow
        elif virtual and timenow <= cls.LAST_STAMP:
            cls.LAST_STAMP += 1
            timenow = cls.LAST_STAMP

        cls.LAST_STAMP = timenow
        return timenow

    @classmethod
    def makeStamps(cls, *args, num=2, **kwargs):
        stamps = []
        for k in range(num):
            stamps.append(cls.stampNow(*args, **kwargs))

        return stamps

    def syncInfoFilled(self):
        return (
            (self._syncID is not None) and
            (self._syncStamp is not None) and
            (self._syncHash is not None)
        )

    def setSyncHash(self, syncHash):
        self._syncHash = syncHash

    def setSyncID(self, syncID):
        self._syncID = syncID

    def setSyncStamp(self, syncStamp=None):
        if syncStamp is None:
            syncStamp = self.stampNow()

        syncStamp = int(syncStamp)
        assert self._syncStamp is None
        self._syncStamp = syncStamp

    def fillSyncInfo(self, syncID, syncHash, syncStamp=None):
        self.setSyncID(syncID)
        self.setSyncStamp(syncStamp)
        self.setSyncHash(syncHash)

    def toDict(self):
        return self.toSyncDict()

    def toExtraDict(self):
        return self.toDict()

    def __repr__(self):
        args = self.toExtraDict()
        data = ', '.join([
            f'{key}={repr(args[key])}'
            for key in args
        ])

        name = self.__class__.__name__
        return f'{name}({data})'

    @property
    def syncID(self):
        return self._syncID

    @property
    def syncHash(self):
        return self._syncHash

    @property
    def syncStamp(self):
        return self._syncStamp

