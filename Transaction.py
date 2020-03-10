class Transaction(object):
    def __init__(
        self, origin, slotHash, operation, rawdata,
        syncHash=None, syncStamp=None, syncID=None
    ):
        if syncHash is True:
            syncHash = slotHash

        self.origin = origin
        self.slotHash = slotHash
        self.operation = operation
        self.rawdata = rawdata

        self.syncHash = syncHash
        self.syncStamp = syncStamp
        self.syncID = syncID

    def encode(self):
        return {
            'origin': self.origin,
            'slotHash': self.slotHash,
            'operation': self.operation,
            'rawdata': self.rawdata,
            'syncHash': self.syncHash,
            'syncStamp': self.syncStamp,
            'syncID': self.syncID
        }
