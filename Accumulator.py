import time

class Accumulator(object):
    def __init__(self, cursor):
        self.cursor = cursor
        self.mapping = {}

    def execute(self, query, args):
        if query not in self.mapping:
            self.mapping[query] = []

        self.mapping[query].append(args)

    def executeAll(self):
        for query in self.mapping:
            startTime = time.time()
            args = self.mapping[query]
            self.cursor.executemany(query, args)
            endTime = time.time()
            duration = endTime - startTime
            # print('DIRD', query, duration)

        self.mapping = {}
