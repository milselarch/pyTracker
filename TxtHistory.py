import TimeDay
import TimeSlot

from collections import deque
import datetime
import re

Datetime = datetime.datetime
TimeSlot = TimeSlot.TimeSlot
Day = TimeDay.Day

"""
v0-20:
------------------------------------
added public option slots and validation

v0-10:
------------------------------------
added self.filename, recording filename when opening
"""


class History(object):
    def __init__(self):
        self.lastFilename = None
        self.filename = None
        self.loadType = None
        self._days = deque([])
        self.mapping = {}

    @property
    def days(self):
        return self._days

    def __len__(self):
        return len(self.days)

    def __getitem__(self, item):
        if type(item) == int:
            return self.days[item]
        
        elif type(item) == str:
            return self.mapping[item]
            
    """
    def __getattr__(self,*args):
        print(23423)
        print(*args)
    """

    def findByEpochDays(self, epochDays):
        datestr = Day.toDatestring(epochDays)
        return self[datestr]

    def index(self, day):
        for k in range(len(self.days)):
            if self.days[k] == day:
                return k

        return -1
    
    def readChunks(self,filename='slot history.txt'):
        print("FOLEOPNE", filename)

        rawData = open(filename).read()
        regex = re.compile("-{5,}").findall(rawData)
        for r in regex:
            assert(r == '----------------')
            # assert length of seperator is correct
            
        #print(regex)
        rawData = rawData.split('----------------')
        #print(rawData)

        for k in range(len(rawData)):
            rawData[k] = rawData[k].rstrip()
            rawData[k] = rawData[k].split('\n')
            rawData[k] = [s.strip() for s in rawData[k]]

            if k != 0:
                assert rawData[k][0] == ''
                rawData[k] = rawData[k][1:]
                
            #print(rawData[k])
                        
        return rawData

    def filterDate(self,date):
        return self.oldFilterDate(date)

    def oldFilterDate(self,date):
        valid = True
        debt = None

        if 'C ' in date:
            date = date[date.index('C ')+1:].strip()
            valid = 'C'
        elif 'S ' in date:
            date = date[date.index('S ')+1:].strip()
        elif 'F ' in date:
            date = date[date.index('F ')+1:].strip()
            valid = 'F'
        elif 'X ' in date:
            date = date[date.index('X ')+1:].strip()
            valid = False
        elif 'N ' in date:
            date = date[date.index('N ')+1:].strip()
            valid = False

        if ' ' in date:
            print('DEBT-SHOW', date)
            debt = date[date.index(' '):].strip()
            if debt[-1] == '.':
                debt.replace('.', '.5')

            debt = float(debt)
            
            #print(debt)
            date = date[:date.index(' ')]

        if ':' in date:
            raise ValueError("WHY HAS ':'", date)

        return date, valid, debt

    def getSlots(self,chunk):
        slots = chunk
        if '' in chunk:
            slots = chunk[:chunk.index('')]
            reasons = chunk[chunk.index(''):]
            while '' in reasons:
                reasons.remove('')

        else:
            reasons = []

        return(slots,reasons)

    def getDay(
        self, rawSlots, date, valid, reasons,
        debt=None, fake=False, editable=False, ID=None,
        syncID=None, syncHash=None, syncStamp=None
    ):
        # chunk this wth the data
        slots, i = [], 0
        #print(debt)

        day = TimeDay.Day(
            date=date, reasons=reasons, valid=valid,
            stamp=True, debt=debt, fake=True,
            editable=editable, syncID=syncID, syncHash=syncHash,
            syncStamp=syncStamp
        )

        if fake is False:
            ID = Day.toEpochDays(date) if ID is None else ID
            day.unfakeWithID(ID)
        
        while i < len(rawSlots):
            rawSlot = rawSlots[i]
            
            if '0.5 ' in rawSlot and rawSlot.index('0.5 ') == 0:
                rawSlot = rawSlot[rawSlot.index('0.5 ')+4:]
                slot = {'name': rawSlot, 'duration': 0.5}

            elif re.match('^:\d{0,2}\s.+', rawSlot):
                rawTimeText = (rawSlot[1:rawSlot.index(' ')])
                minutes = int(rawTimeText)
                rawSlot = rawSlot[rawSlot.index(' ') + 1:]
                slot = {'name': rawSlot, 'duration': minutes / 60}

            elif re.match('^1?\d?:[1-5]?\d?:[1-5]?\d?\s.+', rawSlot):
                # :33:54 XXX  :33 XXX
                rawTimeText = (rawSlot[:rawSlot.index(' ')])
                sections = tuple(map(int, [
                    '0' if chunk == '' else chunk
                    for chunk in rawTimeText.split(':')
                ]))

                if len(sections) == 1:
                    seconds = sections[0] * 60
                elif len(sections) == 2:
                    seconds = sections[0] * 60 + sections[1]
                elif len(sections) == 3:
                    hh, mm, ss = sections
                    seconds = hh * 3600 + mm * 60 + ss
                else:
                    raise SyntaxError(f'TOO MANY COLONS {sections}')

                rawSlot = rawSlot[rawSlot.index(' ')+1:]
                slot = {'name': rawSlot, 'duration': seconds/3600}

            elif re.match('^:\d{0,2}:\d{0,2}\s.+', rawSlot):
                seconds = (rawSlot[1:rawSlot.index(' ')])

                if ":" in seconds:
                    # :33:54
                    parts = seconds.split(':')
                    parts = [0 if s == '' else int(s) for s in parts]
                    assert len(parts) == 2
                    seconds = parts[0] * 60 + parts[1]
                else:
                    # :33
                    seconds = int(seconds) * 60

                rawSlot = rawSlot[rawSlot.index(' ') + 1:]
                slot = {'name': rawSlot, 'duration': seconds / 3600}

            else:
                slot = {'name': rawSlot, 'duration': 1}
                #sequence.append((1,slot))

            if slot['name'] == 'socialised':
                slot['surplus'] = 1
            elif slot['name'][0] in '+-':
                slot['surplus'] = 1 if slot['name'][0] == '+' else -1
                slot['name'] = slot['name'][1:]
            else:
                slot['surplus'] = 0
                
            i += 1
            slot['durationAsHours'] = True
            slot['stamp'] = True
            day.addRawSlot(slot)

        """
        slots.append(
            {'name': 'test', 'duration': 1214/3600, 'surplus': 1}
            )
        """

        return day

    def assertNotEmpty(self):
        #print(self.days)
        assert len(self.days) != 0

    def dateFromString(self, date):
        date = Datetime.strptime(date, "%d-%m-%Y")
        return date

    def stringFromDate(self, date):
        formatString = '{d.day}-{d.month}-{d.year}'
        dateString = formatString.format(d=date)
        return dateString

    def chainDay(self, day):
        if len(self.days) == 0:
            self.days.append(day)
            return False

        currentDay = self.days[-1]
        epochDays = day.getEpochDays()
        currentEpochDays = currentDay.getEpochDays()
        assert epochDays == currentEpochDays - 1

        currentDay.nextDay = day
        day.prevDay = currentDay
        self.days.append(day)
        self.mapping[day.date] = day
        return True

    def revChainDay(self, day):
        if len(self.days) == 0:
            self.days.append(day)
            return False

        firstDay = self.days[0]
        epochDays = day.getEpochDays()
        currentEpochDays = firstDay.getEpochDays()
        assert epochDays == currentEpochDays - 1

        day.nextDay = firstDay
        firstDay.prevDay = day
        self.days.appendleft(day)
        self.mapping[day.date] = day
        firstDay.resetAllCarries()
        return True

    def patchDays(self, days, editable=None, callback=None):
        dtref = Datetime.now() + datetime.timedelta(hours=2)
        todayStringDate = self.stringFromDate(dtref)
        DEFAULT_DAY_STATUS = 'F'
        patchedDays = []

        self.mapping = {}
        if (editable is None) and (len(days) > 0):
            lastDay = days[-1]
            editable = lastDay.editable

        today = self.getDay(
            editable=editable,
            date=todayStringDate,
            rawSlots=[],
            reasons=[],
            valid=DEFAULT_DAY_STATUS,
            debt=None,
            fake=True
        )

        lastEpochDays = today.getEpochDays() - 1
        if len(days) > 0:
            lastEpochDays = days[-1].getEpochDays()

        if today.getEpochDays() > lastEpochDays:
            self.mapping[today.date] = today
            days.append(today)

        for k in range(len(days)):
            day = days[k]
            patchedDays.append(days[k])
            # print('DEBT', debt)
            # print('DAY', day)

            if k != len(days) - 1:
                nextDay = days[k + 1]
                # print('NEXTDAY', nextDay)

                nextDate = self.dateFromString(nextDay.date)
                date = self.dateFromString(day.date)
                daysPassed = (nextDate - date).days

                if daysPassed < 0:
                    print('NON-CHRONOLOGICAL', day.date, nextDay.date)
                elif daysPassed == 0:
                    print('DUPLICATE DATE', nextDay.date)

                # print("DAYSPASS", day.date, k, len(days) - 1, daysPassed, day.epochDays, nextDay.epochDays)
                assert daysPassed >= 1

                extraDays = 1
                while daysPassed > 1:
                    newDate = date + datetime.timedelta(days=extraDays)
                    newDateString = self.stringFromDate(newDate)
                    newDay = self.getDay(
                        editable=day.editable,
                        date=newDateString,
                        rawSlots=[],
                        reasons=[],
                        valid=DEFAULT_DAY_STATUS,
                        debt=None,
                        fake=True
                    )

                    # print(newDay.date, 'NEW', day.date, nextDay.date)
                    # print('NEWDATESTRING', day.date, newDay.date, nextDay.date)
                    # input('MEH >> ')
                    patchedDays.append(newDay)
                    daysPassed -= 1
                    extraDays += 1

        prevDay = None
        for i in range(len(patchedDays)):
            currentDay = patchedDays[i]
            self.mapping[currentDay.date] = currentDay
            nextDay = None

            if callback is not None:
                callback(currentDay)

            if i < len(patchedDays) - 1:
                nextDay = patchedDays[i + 1]
                currentDay.nextDay = nextDay

            if prevDay is not None:
                currentDay.prevDay = prevDay

            prevDay = currentDay

        # print(f'PENTOS {today} {today.getDebt()}')
        return patchedDays

    def fillDebt(self, days):
        pass

    def _fillDebt(self, days):
        dentalSessions = {'B': 0, 'F': 0, 'W': 0}
        prevDebt = 0

        for k in range(len(days)):
            if days[k].debt is None:
                prevDebt += days[k].getSurplus()
                days[k].getDental(dentalSessions)
                days[k].debt = prevDebt

            else:
                prevDebt = days[k].debt

        return days

    def read(self, filename=None, output=False):
        self.loadType = 'file'

        if filename == None:
            if self.filename == None:
                filename = 'slot history.txt'
            else:
                filename = self.filename

        else:
            self.filename = filename

        self.lastFilename = filename
        data = self.readChunks(filename)
        self.mapping = {}

        days = []
        prevDate = ''
        prevDebt = 0
        prevValid = False
        debt = 0

        for k in range(len(data)):
            #print(data[k])
            date, valid = '', None
            
            if k != len(data) - 1:
                header = data[k][-1]
                del data[k][-1]
                date, valid, debt = self.filterDate(header)

            #print(date, prevDebt, debt)
            slots, reasons = self.getSlots(data[k])

            if k != 0:
                ID = Day.toEpochDays(prevDate)
                day = self.getDay(
                    slots, prevDate, prevValid, reasons, prevDebt
                )

                assert '-' in day.date
                self.mapping[day.date] = day
                days.append(day)
                
            prevDate = date
            prevValid = valid
            prevDebt = debt

        days = self.patchDays(days[::-1])
        # days = self.fillDebt(days)
        self.assignDays(days)

        if output:
            return

    def assignDays(self, days):
        self._days = deque(days)

    def exportFile(self, fileobj):
        strdays = []

        for day in self.days:
            valid = day.getRawValid()
            if valid is False:
                valid = ''
            elif valid is True:
                valid = ''

            valid = '' if valid == '' else valid + ' '
            daystr = f'{valid}{day.date}'
            daystr += '\n----------------\n'

            for slot in day.timeSlots:
                if slot.deleted:
                    continue

                duration = slot.getDuration()
                hours = round(duration // 3600)
                minutes = round((duration // 60) % 60)
                seconds = round(duration % 60)

                surplus = ''
                if slot.surplus == 1:
                    surplus = '+'
                elif slot.surplus == -1:
                    surplus = '-'

                header = f"{hours}:{minutes}:{seconds}"
                slotstr = f'{header} {surplus}{slot.name}'
                daystr += slotstr + '\n'

            comments = day.getComments()
            if type(comments) == tuple:
                comments = '\n'.join(comments)

            const = '----------------\n'
            while const in comments:
                comments.replace(const, '')

            if comments != '':
                daystr += '\n' + comments + '\n'

            strdays.append(daystr)

        strdays = strdays[::-1]
        histstr = '\n'.join(strdays)
        fileobj.write(histstr)
        return histstr

