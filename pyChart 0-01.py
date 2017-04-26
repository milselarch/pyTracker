import shelve

import importlib
txtHistory = importlib.__import__('history parser 0-03')

"""
pyChart v0-01
------------------------------------
keep prompting for what classifications belong to what time slots
(classifications are fixed for now)

GPA           40     30         
income        24     21        
NS            14.4   14.7       
productivity  8.64   10.29      
liabilities   5.184  7.203          
others        7.776  16.807         
"""

def frac(a,p): return (1-a)*(a**p)

sortData = shelve.open('sorts v0-01','rw')
history = txtHistory.history()
history.read()

def ask(question, validator=lambda x:x):
    while 1:
        answer = validator(input(question))
        if answer != False:
            return answer

def validate(val):
    vals = val.split(' ')
    intValues = []
    
    for val in vals:
        try:
            val = int(val)
            if val in (1,2,3,4,5,6):
                intValues.append(val)
            else:
                return False
            
        except ValueError:
            return False

    return intValues

questionTemplate = """
Choose time slot classification for:
------------------------------------
%s
date: %s
%s hour time slot

1 - GPA
2 - income
3 - NS
4 - productivity
5 - liabilities
6 - others
> """

knownTemplate = """
%s
date: %s
%s hour time slot
type: %s
""".rstrip()

def formatIntOptions(options):
    typeList = []
    
    for option in options:
        print(option)
        slotType = [
            'GPA','income','NS','productivity'
            ,'liabilities','others'
            ][option-1]
        typeList.append(slotType)

    return typeList

def wipe():
    for key in sortData:
        del sortData[key]

def start():
    for k in range(len(history)):
        day = history[len(history)-k-1]
        if day['date'] == '1-10-2016': break
        
        for duration, subject in day['sequence']:
            if subject not in sortData:
                #print(dat
                question = questionTemplate%(subject,day['date'],duration)
                options = ask(question, validate)

                sortData[subject] = {'type': options}

            else:
                details = knownTemplate%(
                    subject,day['date'],duration,
                    formatIntOptions(sortData[subject]['type'])
                    )
                print(details)
                
         #print(subject)

def getNewPercents(*subjects):
    parts = {}
    duration = 1
    
    for subject in subjects:
        if subject in sortData:
            typeList = sortData[subject]['type']
            print(typeList)

            weight = len(typeList)**-1
            for slotType in typeList:
                if slotType not in parts:
                    parts[slotType] = 0

                parts[slotType] += duration*weight
                print(sum([parts[c] for c in parts]))

        else:
            print('ALLOCATION UNKNOWN')

    maxWeight = sum([parts[c] for c in parts])
    for option in parts:
        slotType = [
            'GPA','income','NS','productivity'
            ,'liabilities','others'
            ][option-1]

        percent = round(100*parts[option]/maxWeight,2)
        print(slotType+': '+str(percent)+'%')

def getPercents():
    parts = {}

    for k in range(len(history)-1,0,-1):
        day = history[k]
        if day['date'] == '1-10-2016': break

        for duration, subject in day['sequence']:
            if subject in sortData:
                typeList = sortData[subject]['type']
                print(typeList)

                weight = len(typeList)**-1
                for slotType in typeList:
                    if slotType not in parts:
                        parts[slotType] = 0

                    parts[slotType] += duration*weight
                    print(sum([parts[c] for c in parts]))

            else:
                print('ALLOCATION UNKNOWN')

        #print(day)

    maxWeight = sum([parts[c] for c in parts])
    for option in parts:
        slotType = [
            'GPA','income','NS','productivity'
            ,'liabilities','others'
            ][option-1]

        percent = round(100*parts[option]/maxWeight,2)
        print(slotType+': '+str(percent)+'%')


getPercents()


