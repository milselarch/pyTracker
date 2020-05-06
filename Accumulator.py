import sqlite3
import time


class Accumulator(object):
    def __init__(self, cursor):
        self.cursor = cursor
        self.mapping = {}

    @property
    def rowcount(self):
        return self.cursor.rowcount

    def execute(self, query, args):
        if query not in self.mapping:
            self.mapping[query] = []

        self.mapping[query].append(args)

    def executeAll(self):
        for query in self.mapping:
            startTime = time.time()
            args = self.mapping[query]

            try:
                self.cursor.executemany(query, args)
            except sqlite3.IntegrityError as e:
                print('QUERY FAILED', query)
                print('ARGS USED', args)
                raise e

            endTime = time.time()
            duration = endTime - startTime
            # print('DIRD', query, duration)

        self.mapping = {}
