class CmdTypes(object):
    def __init__(self):
        self.names = [
            'SWAP_SLOTS',
            'EDIT_SLOT',
            'READ_DB',
            'READ_TXT',
            'READ'
        ]

    def __getattr__(self, item):
        # print("INDEX ATTR", item, self.names)
        self.names.index(item)
        return item