class CmdTypes(object):
    def __init__(self):
        self.names = [
            'READ_DB',
            'READ_TXT',
            'READ'
        ]

    def __getattr__(self, item):
        self.names.index(item)
        return item