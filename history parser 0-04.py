import copy
import re

"""
a = history(); a.read(output=False)

sum([len([slot for slot in f['slots'] if
('MAD ' in slot)]) for f in a])+sum([len([slot for slot in f['half-slots'] if
('MAD ' in slot)]) for f in a])//2

sum([len([slot for slot in f['slots'] if
('CPR' in slot or 'CPT' in slot)]) for f in a])

sum([len([slot for slot in f['slots'] if
('mapp' in slot.lower())]) for f in a])

([[slot for slot in f['slots'] if
('emath' in slot.lower() or ('cs' not in slot.lower() and
'amath' not in slot.lower() and 'math' in slot.lower()))] for f in a])

sum([len([slot for slot in f['slots'] if
('emath' in slot.lower() or ('cs' not in slot.lower() and
'amath' not in slot.lower() and 'math' in slot.lower()))])
for f in a])

sum([len([slot for slot in f['slots'] if
('emath' in slot.lower() or ('cs' not in slot.lower() and
'amath' not in slot.lower() and 'math' in slot.lower()))]) for f in a])

sum([len([slot for slot in f['slots'] if
('emath' in slot.lower() or ('cs' not in slot.lower() and
'amath' not in slot.lower() and 'math' in slot.lower()))])
for f in a.days[a.index(a['18-4-2016']):]])

sum([len([slot for slot in f['slots'] if
('emath' in slot.lower() or ('cs' not in slot.lower() and
'amath' not in slot.lower() and 'math' in slot.lower()))])
for f in a])

('emath' in slot.lower() or ('cs' not in slot.lower() and
'amath' not in slot.lower() and 'math' in slot.lower()))]
for f in a.days[a.index(a['18-4-2016']):]]

sum([len([slot for slot in f['slots'] if 'cs math' in slot.lower()])
for f in a.days[a.index(a['18-4-2016']):]])

sum([len([slot for slot in f['slots'] if 'cs math' in slot.lower()])
for f in a])

sum([len([slot for slot in f['slots'] if 'cs math' in slot.lower()])
for f in a.days[a.index(a['19-10-2015']):a.index(a['12-12-2015'])]])

sum([len([slot for slot in f['slots'] if 'cs math' in slot.lower()])
for f in a.days[a.index(a['27-2-2016']):a.index(a['16-4-2016'])]])

[[slot for slot in f['slots'] if 'cs math' in slot.lower()]
for f in a.days[a.index(a['27-2-2016']):a.index(a['16-4-2016'])]]

m = [([slot for slot in f['slots'] if 'cs math' in slot.lower()],f['date'])
for f in a]
for x in m: print(x[-1],x[0])

sum([len([slot for slot in f['slots'] if
'amath' in slot.lower()]) for f in a])

sum([len([slot for slot in f['slots'] if
'steam' in slot.lower() or 'letter' in slot.lower()]) for f in a])

[[slot for slot in f['slots'] if
'c++' in slot.lower() or 'DSA' in slot or 'SPROG' in slot] for f in a]

sum([len([slot for slot in f['slots'] if
'c++' in slot.lower() or 'DSA' in slot or 'SPROG' in slot])
for f in a])

sum([len([slot for slot in f['slots']])
for f in a])

sum([len([slot for slot in f['slots'] if
('mapp' in slot.lower())]) for f in a])

c = 0
for k in x: c += len(k); print(
    str(c)+' '*(3-len(str(c))),' ',"-"*len(k)
    )

sum([len([slot for slot in f['slots']])
for f in a.days[a.index(a['17-4-2016']):]])

sum([len([slot for slot in f['slots'] if
('mapp' in slot.lower())])
for f in a.days[a.index(a['17-4-2016']):]])/sum(
[len([slot for slot in f['slots']])
for f in a.days[a.index(a['17-4-2016']):]])

sum([len([slot for slot in f['slots'] if
('cpr' in slot.lower())])
for f in a.days[a.index(a['17-4-2016']):]])/sum(
[len([slot for slot in f['slots']])
for f in a.days[a.index(a['17-4-2016']):]])

sum([len([slot for slot in f['slots'] if
('steam' in slot.lower() or 'letter' in slot.lower())])
for f in a.days[a.index(a['17-4-2016']):]])/sum(
[len([slot for slot in f['slots']])
for f in a.days[a.index(a['17-4-2016']):]])

sum([len([slot for slot in f['slots'] if
('emath' in slot.lower())])
for f in a.days[a.index(a['17-4-2016']):]])/sum(
[len([slot for slot in f['slots']])
for f in a.days[a.index(a['17-4-2016']):]])

sum([len([slot for slot in f['slots'] if
('amath' in slot.lower())])
for f in a.days[a.index(a['17-4-2016']):]])/sum(
[len([slot for slot in f['slots']])
for f in a.days[a.index(a['17-4-2016']):]])
"""

class history(object):
    def __init__(self):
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
        rawData = open(filename).read()
        regex = re.compile("-{3,}").findall(rawData)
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
        valid = True
            
        if 'S ' in date:
            date = date[date.index('S ')+1:].strip()

        if 'C ' in date:
            date = date[date.index('C ')+1:].strip()
            valid = 'C'
            
        if 'F ' in date:
            date = date[date.index('F ')+1:].strip()
            valid = bool

        if 'X ' in date:
            date = date[date.index('X ')+1:].strip()
            #print("INVALID", date)
            valid = False

        if 'N ' in date:
            date = date[date.index('N ')+1:].strip()
            #print("INVALID", date)
            valid = None
        
        if ' ' in date:
            #print(date)
            date = date[:date.index(' ')]
            
        if ':' in date:
            raise ValueError("WHY HAS ':'",date)

        return(date,valid)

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

    def getDay(self,slots,date,valid,reasons):
        halfs, sequence, i = [], [], 0
    
        while i < len(slots):
            slot = slots[i]
            if '0.5 ' in slot and slot.index('0.5 ') == 0:
                slot = slot[slot.index('0.5 ')+4:]
                halfs.append(slot)
                sequence.append((0.5,slot))
                del slots[i]

            else:
                sequence.append((1,slot))
                i += 1

        hours = len(slots)+len(halfs)/2

        if valid == bool:
            valid = hours >= 6
            valid &= 'socialised' in halfs
            #valid &= 'walk' in halfs+slots

        if valid == 'C':
            valid = hours >= 3
            valid &= 'socialised' in halfs+slots
            #valid &= 'walk' in halfs+slots
            
        day = {
            'date': date, 'slots': slots, 'reasons': reasons
            ,'half-slots': halfs, 'hours': hours, 'sequence': sequence
            ,'valid': valid and (hours >= 3)
            }
        return(day)
    
    def read(self,filename='slot history.txt',output=True):
        data = self.readChunks(filename)
        self.mapping = {}
        self.days = []
        
        prevDate = ''
        prevValid = False

        for k in range(len(data)):
            #print(data[k])
            date, valid = '', None
            
            if k != len(data)-1:
                header = data[k][-1]
                del data[k][-1]
                
                date, valid = self.filterDate(header)

            slots, reasons = self.getSlots(data[k])

            if k != 0:
                day = self.getDay(slots,prevDate,prevValid,reasons)
                #print('DAY IS', day)
                if ('-' not in day['date']):
                    print('WTF IS THIS\n'*10)

                self.mapping[day['date']] = day
                self.days.append(day)
                
            prevDate = date
            prevValid = valid
            
        self.days = self.days[::-1]

        if output == True:
            return(self.days)
    
if __name__ == '__main__':
    hist = history()
    #days = hist.read()
    #for day in days:
    #    print(day['slots'],day['half-slots'])
