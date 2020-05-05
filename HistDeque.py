from collections import deque
from TimeDay import Day
from TimeSlot import TimeSlot
import bisect


class SafeDict(dict):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def __setitem__(self, key, value):
        raise NotImplementedError

    def set(self, key, value):
        super().__setitem__(key, value)


class HistDeque(deque):
    def __init__(self, *days):
        deque.__init__(self, [])
        self.mapping = SafeDict({})
        self.orderings = SafeDict({})
        self.orderList = []

        for day in days:
            self.append(day)

    def __getitem__(self, item):
        if type(item) == int:
            return super().__getitem__(item)
        elif type(item) == str:
            return self.mapping[item]
        else:
            raise NotImplementedError

    def onSlotOrderUpdate(self, ordering, prevOrdering, slot):
        if prevOrdering in self.orderings:
            # print('REORDER', ordering, prevOrdering)
            self.orderList.remove(prevOrdering)
            del self.orderings[prevOrdering]

        assert isinstance(slot, TimeSlot)
        if ordering is not None:
            assert ordering not in self.orderings
            bisect.insort(self.orderList, ordering)
            self.orderings.set(ordering, slot)

    def orderingToIndex(self, ordering):
        return self.orderList.index(ordering)

    def indexToOrdering(self, index):
        return self.orderList[index]

    def maxOrdering(self):
        return max(self.orderList)

    def minOrdering(self):
        return min(self.orderList)

    def hasOrdering(self, ordering):
        return ordering in self.orderList

    def assignDay(self, day):
        assert isinstance(day, Day)
        assert day.date not in self.mapping
        self.mapping.set(day.date, day)

        if day.history is None:
            day.setHistory(self)

    def append(self, day):
        assert isinstance(day, Day)
        self.assignDay(day)
        super().append(day)

    def appendleft(self, day):
        assert isinstance(day, Day)
        self.assignDay(day)
        super().appendleft(day)

    def indexByDay(self, day):
        for k in range(len(self)):
            if self[k] == day:
                return k

        return -1
