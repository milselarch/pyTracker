import copy
import datetime
import re

"""
v0-20:
------------------------------------
added public option slots and validation

v0-10:
------------------------------------
added self.filename, recording filename when opening
"""

class Day(object):
    records = {}

    def __init__(self, date, timeSlots, reasons, valid, debt=0):
        self.date = date
        self.timeSlots = timeSlots
        self.reasons = reasons
        self.valid = valid
        
        self.debt = debt
        self.dental = None
        #print(date,self.getValid())

        """
        pattern = re.compile("([0-9]+)-([0-9]+)-([0-9]+)")
        groups = pattern.match(date).groups()
        dd, mm, yy = [int(value) for value in groups]
        self.datetime = datetime.datetime(yy, mm, dd)
        type(self).records[self.datetime] = self
        """

    def getDatetime(self):
        pattern = re.compile("([0-9]+)-([0-9]+)-([0-9]+)")
        groups = pattern.match(self.date).groups()
        dd, mm, yy = [int(value) for value in groups]
        date = datetime.datetime(yy, mm, dd)
        return date

    def getEpochDays(self):
        date = self.getDatetime()
        days = (date - datetime.datetime(1970,1,1)).days
        return days

    def encode(self):
        return {
            'date': self.date,
            'timeSlots': self.timeSlots,
            'reasons': self.reasons,
            'valid': self.valid,
            'debt': self.debt
            }

    def getSurplus(self):
        return sum([
            slot['surplus']*slot['duration']
            for slot in self.timeSlots
            ])

    @staticmethod
    def isDentalSlot(slot):
        regexFlags = "([BWF])?" * 3
        pattern = re.compile('dental care: %s(?:\s.*)?$' % regexFlags)
        regex = pattern.match(slot['name'])
        if regex == None: return False  # no match
        return True

    def getSocialisedTime(self):
        duration = 0

        for slot in self.timeSlots:
            if self.isDentalSlot(slot):
                duration += slot['duration']

        duration += self.getSlotsHourCount('walk', 'socialised')
        return duration

    def getDental(self, sessions):
        regexFlags = "([BWF])?" * 3
        pattern = re.compile('dental care: %s(?:\s.*)?$' % regexFlags)

        for slot in self.timeSlots:
            regex = pattern.match(slot['name'])
            if regex == None: continue # no match
            matches = regex.groups()
            #print(matches)

            for flag in matches:
                if flag in sessions:
                    sessions[flag] += 1

        #print("SASS", sessions)
        self.assignDental(sessions)
        sessions["B"] = max([-2, sessions["B"] - 2])
        sessions["W"] = max([-2, sessions["W"] - 2])
        sessions["F"] = max([-1, sessions["F"] - 1])
        return sessions

    def assignDental(self, sessions):
        #print(self.date, sessions)
        self.dental = copy.deepcopy(sessions)

    def isDentalValid(self):
        if self.dental == None:
            return False

        for flag in self.dental:
            if self.dental[flag] < 0:
                return False

        return True

    def getHours(self):
        return sum([slot['duration'] for slot in self.timeSlots])

    def getSlotsHourCount(self,*slotNames):
        hours = 0

        for name in slotNames:
            hours += sum([
                slot['duration'] for slot in self.timeSlots
                if slot['name'] == name
                ])

        return hours

    def getValid(self):
        valid = self.valid
        hours = self.getHours()
        socialised = 'socialised' in [
            slot['name'] for slot in self.getSlots(0.5)
            ] or self.isDentalValid()
        
        if valid == 'F':
            valid = (hours >= 6) and socialised
        elif valid == 'C':
            valid = socialised

        valid &= (hours >= 3)
        return valid

    def getSlots(self,duration=None):
        if duration == None:
            return [slot for slot in self.timeSlots]
        else:
            return [
                slot for slot in self.timeSlots
                if (slot['duration'] == duration)
                ]

class History(object):
    def __init__(self):
        self.filename = None
        self.days = []
        self.mapping = {}

    def __len__(self):
        return(len(self.days))

    def __getitem__(self,item):
        if (type(item) == int):
            return(self.days[item])
        
        elif type(item) == str:
            return(self.mapping[item])
            
    """
    def __getattr__(self,*args):
        print(23423)
        print(*args)
    """

    def index(self,day):
        for k in range(len(self.days)):
            if self.days[k] == day:
                return(k)

        return(-1)
    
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
                        
        return(rawData)

    def filterDate(self,date):
        return self.oldFilterDate(date)

    def oldFilterDate(self,date):
        valid = True
        debt = None

        if 'C ' in date:
            date = date[date.index('C ')+1:].strip()
            valid = 'C'
        if 'S ' in date:
            date = date[date.index('S ')+1:].strip()
        if 'F ' in date:
            date = date[date.index('F ')+1:].strip()
            valid = 'F'
        if 'X ' in date:
            date = date[date.index('X ')+1:].strip()
            valid = False
        if 'N ' in date:
            date = date[date.index('N ')+1:].strip()
            valid = False
        
        if ' ' in date:
            #print(date)
            debt = date[date.index(' '):].strip()
            if debt[-1] == '.': debt.replace('.','.5')
            debt = float(debt)
            
            #print(debt)
            date = date[:date.index(' ')]

        if ':' in date:
            raise ValueError("WHY HAS ':'",date)

        return(date,valid,debt)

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

    def getDay(self,rawSlots,date,valid,reasons,debt=None):
        # chunk this wth the data
        halfs, slots, i = [], [], 0
        #print(debt)
        
        while i < len(rawSlots):
            rawSlot = rawSlots[i]
            
            if '0.5 ' in rawSlot and rawSlot.index('0.5 ') == 0:
                rawSlot = rawSlot[rawSlot.index('0.5 ')+4:]
                slot = {'name': rawSlot, 'duration': 0.5}

                #halfs.append(slot)
                #sequence.append((0.5,slot))
                #del rawSlots[i]

            elif re.match('^:[0-5]?[0-9](:[0-5]?[0-9])?\s.+', rawSlot):
                # :33:54 XXX  :33 XXX
                seconds = (rawSlot[1:rawSlot.index(' ')])
                if ":" in seconds:
                    seconds = tuple(map(int, seconds.split(':')))
                    assert len(seconds) == 2
                    seconds = seconds[0]*60 + seconds[1]
                else:
                    seconds = int(seconds)*60
                    
                rawSlot = rawSlot[rawSlot.index(' ')+1:]
                slot = {'name': rawSlot, 'duration': seconds/3600}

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
            slots.append(slot)

        """
        slots.append(
            {'name': 'test', 'duration': 1214/3600, 'surplus': 1}
            )
        """
        day = Day(date,slots,reasons,valid,debt)
        return(day)

    def assertNotEmpty(self):
        #print(self.days)
        assert len(self.days) != 0
    
    def read(self,filename=None,output=False):
        if filename == None:
            if self.filename == None:
                filename = 'slot history.txt'
            else:
                filename = self.filename

        else:
            self.filename = filename

        data = self.readChunks(filename)
        self.mapping = {}
        self.days = []
        
        prevDate = ''
        prevDebt = 0
        prevValid = False
        debt = 0

        for k in range(len(data)):
            #print(data[k])
            date, valid = '', None
            
            if k != len(data)-1:
                header = data[k][-1]
                del data[k][-1]
                
                date, valid, debt = self.filterDate(header)
                #print(k, date, debt)

            #print(date, prevDebt, debt)
            slots, reasons = self.getSlots(data[k])

            if k != 0:
                day = self.getDay(
                    slots,prevDate,prevValid,reasons,prevDebt
                    )
                #print('DAY IS', day)
                if ('-' not in day.date):
                    print('WTF IS THIS\n'*10)

                self.mapping[day.date] = day
                self.days.append(day)
                
            prevDate = date
            prevValid = valid
            prevDebt = debt

        self.days = self.days[::-1]

        prevDebt = 0
        dentalSessions = {'B': 0, 'F': 0, 'W': 0}
        for k in range(len(self.days)):
            if self.days[k].debt is None:
                prevDebt += self.days[k].getSurplus()
                self.days[k].getDental(dentalSessions)
                self.days[k].debt = prevDebt

            else:
                prevDebt = self.days[k].debt
                
            #print(k,self.days[k].date,self.days[k].debt)

        print(dentalSessions)
        if output == True:
            return(self.days)
    
if __name__ == '__main__':
    hist = History()
    #days = hist.read()
    #for day in days:
    #    print(day['slots'],day['half-slots'])
