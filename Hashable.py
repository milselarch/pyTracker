import time
import json

import mTypes


class Hashable(object):
    def __init__(self, syncHash=None, syncStamp=None, syncID=None):
        self.syncHash = syncHash
        self.syncStamp = syncStamp
        self.syncID = syncID

    def toHashableDict(self):
        raise NotImplemented

    def toSyncDict(self):
        return mTypes.Dict(
            syncID=self.syncID,
            syncHash=self.syncHash,
            syncStamp=self.syncStamp
        )

    def encode(self):
        return self.jsonEncode()

    def jsonEncode(self, item=None):
        item = self.toHashableDict() if item is None else item
        json_string = json.dumps(item, sort_keys=True)
        return json_string

    def pyToJson(self, item=None):
        item = self.toHashableDict() if item is None else item
        json_string = self.jsonEncode(item)
        json_object = json.loads(json_string)
        return json_object

    @staticmethod
    def stampNow():
        timenow = int(time.time() * 1000)
        return timenow

    def syncInfoFilled(self):
        return (
            (self.syncID is not None) and
            (self.syncStamp is not None) and
            (self.syncHash is not None)
        )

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
