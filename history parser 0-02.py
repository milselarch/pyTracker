import copy
import re

class history(object):
    def __init__(self):
        self.days = None
        
    def readChunks(self,filename='slot history.txt'):
        rawData = open('slot history.txt').read()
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
            
        if 'F ' in date:
            date = date[date.index('F ')+1:].strip()
            valid = bool

        if 'X ' in date:
            date = date[date.index('X ')+1:].strip()
            #print("INVALID", date)
            valid = False
        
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
        halfs, i = [], 0
    
        while i < len(slots):
            slot = slots[i]
            if '0.5 ' in slot and slot.index('0.5 ') == 0:
                slot = slot[slot.index('0.5 ')+4:]
                halfs.append(slot)
                del slots[i]

            else:
                i += 1

        hours = len(slots)+len(halfs)/2

        if valid == bool:
            valid = hours >= 6
            valid &= 'socialised' in halfs
            #valid &= 'walk' in halfs+slots
            
        day = {
            'date': date, 'slots': slots, 'reasons': reasons
            ,'half-slots': halfs, 'hours': hours
            ,'valid': valid and (hours >= 3)
            }
        return(day)
    
    def read(self,filename='slot history.txt'):
        data = self.readChunks(filename)
        
        days = []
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
                
                days.append(day)
                
            prevDate = date
            prevValid = valid
            
        days = days[::-1]
        self.days = days
        return(days)
    
if __name__ == '__main__':
    hist = history()
    #days = hist.read()
    #for day in days:
    #    print(day['slots'],day['half-slots'])
