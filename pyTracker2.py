from tkinter import *
from tkinter import ttk

import copy

data = open('slot history.txt').read()
data = data.split('----------------')

for k in range(len(data)):
    data[k] = data[k].strip()
    data[k] = data[k].split('\n')
    for i in range(len(data[k])):
        data[k][i] = data[k][i].strip()
        
    #print(data[k])

days = []
prevDate = ''
prevValid = False

for k in range(len(data)):
    #print(data[k])
    date, valid = '', None
    
    if k != len(data)-1:
        date = data[k][-1]
        valid = True
        del data[k][-1]
        
        if 'X ' in date:
            date = date[date.index('X ')+1:].strip()
            #print("INVALID", date)
            valid = False
            
        if 'S ' in date:
            date = date[date.index('S ')+1:].strip()
        if ' ' in date:
            #print(date)
            date = date[:date.index(' ')]
        if ':' in date:
            #print(date)
            date = date[:date.index(':')]

        slots = data[k]
        if '' in data[k]:
            slots = data[k][:data[k].index('')]
            reasons = data[k][data[k].index(''):]
            while '' in reasons:
                reasons.remove('')

        else:
            reasons = []

    if k != 0:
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
            
        day = {
            'date': prevDate, 'slots': slots, 'reasons': reasons
            ,'half-slots': halfs, 'hours': hours
            ,'valid': prevValid and (hours >= 3)
            }
        #print(day)
        if ('-' not in day['date']):
            print('WTF IS THIS\n'*10)
        
        days.append(day)
        
    prevDate = date
    prevValid = valid
    
days = days[::-1]
"""
for day in days:
    print(day['date'], "DATE")
"""

def hexToRgb(value):
    value = value.lstrip('#')
    lv = len(value)
    return tuple(
        int(value[i:i + lv // 3], 16) for i in range(0, lv, lv // 3)
        )

def rgbToHex(rgb):
    return '#%02x%02x%02x' % rgb

class app(Frame):
    def __init__(self, master):
        Frame.__init__(self, master)
        self.days = days
        self.width = 1200
        self.height = 500
        self.baseLine = 350
        self.leftOffset = 50
        self.rightOffset = 50
        self.hourHeight = 20
        self.cHourHeight = 10
        self.dayWidth = 4
        self.botSep = 5
        self.scrollWidth = 0
        self.dateLblSep = 6
        self.dateLblHeight = 12
        self.dateLblBuffer = 5

        self.factor = 0.88
        """
        self.master.overrideredirect(True)
        self.master.geometry("{0}x{1}+0+0".format(
            self.winfo_screenwidth()
            ,self.winfo_screenheight())
        )
        """
        self.master.state('zoomed') #ohhh very nice!
        #self.master.attributes("-fullscreen", True)
        #self.master.resizable(False,False)
        self.make()
        self.grid()

    def make(self):
        width = self.width
        height = self.height
        self.line = Frame(self,height=2,bg='grey96')
        self.line.grid(row=0,column=100,sticky='ew')
        #self.canvasHolder = Frame(self)
        
        self.canvas = Canvas(
            self, width=self.width, height=self.height, bg='white'
            ,highlightthickness=0
            )
        self.bind_all('<MouseWheel>',self.onMouseWheel)
        self.canvas.grid(row=100,column=100)

        self.hScrolly = ttk.Scrollbar(
            self,command=self.canvas.xview,orient='horizontal'
            )
        self.hScrolly.grid(row=200,column=100,sticky='ew')
        self.canvas.config(
            xscrollcommand=self.hScrolly.set
            )

        self.makeSlots()

    def onMouseWheel(self,event):
        # event.delta equantion is not cross-platform
        if self.scrollWidth > self.width:
            self.canvas.xview("scroll",event.delta//120,"units")

    def getColour(self, cLength):
        #base = 0.87854
        #if 3.1 > cLength > 3.001:
        #    cLength = 3.1
            
        base = 0.87854
        red = 255*(base**cLength)
        blue = 255-255*(base**cLength)
        green = 0.35*255

        scale = 255/max((red, blue))
        blue *= scale
        red *= scale

        colours = [red, blue, green]
        for k in range(len(colours)):
            chunk = 31
            """
            if cLength <= 3:
                colours[k] -= colours[k]%chunk
            else:
                colours[k] += chunk-colours[k]%chunk
            """
            colours[k] += chunk-colours[k]%chunk
            colours[k] = min((colours[k],255))
        
        #print(colours)
        colour = rgbToHex(tuple(colours))
        return(colour)

    def makeDayLabel(self,day,pastX,dayWidth=5):
        #day = copy.deepcopy(dayData)
        date = day['date']
        #print('INDEX DAY',days.index(day),k,date)
        monthYear = date[date.index('-')+1:]
        index = self.days.index(day)
        hours = day['hours']

        #print('INDEX DAY',index,k,date)
            
        self.canvas.create_text(
            (pastX+(0.5*dayWidth)//1
             ,self.baseLine-self.dateLblHeight*self.hourHeight
             -self.dateLblBuffer
            )
            ,text=monthYear, fill='grey32'
            ,font=('Anson', 14), tags=('date label',)
            ,anchor='s'
            )
        self.canvas.create_line(
            (pastX+(0.5*dayWidth)//1
             ,self.baseLine-self.dateLblHeight*self.hourHeight
             ,pastX+(0.5*dayWidth)//1
             ,self.baseLine-hours*self.hourHeight-self.dateLblSep
            )
            ,fill='grey82', tags=('date label',)
            )

    def makeSocialSlots(self,day,pastX,dayWidth):
        #print(pastX,dayWidth)
        hours = day['hours']
        walks = day['slots'].count('walk')
        walks += day['slots'].count('socialised')
        walks += day['half-slots'].count('walk')/2
        walks += day['half-slots'].count('socialised')/2
        #hours -= walks

        if day['valid'] == True:
            fill = '#417aeb'
        else:
            fill = '#e84444' #'#f65050'
        
        self.canvas.create_rectangle(
            pastX,self.baseLine
            ,pastX+dayWidth
            ,self.baseLine-hours*self.hourHeight
            ,fill=fill, width=0
            )

        if walks != 0:
            if day['valid'] == True:
                wfill = '#95b3ef' #'#6699FF'
            else:
                wfill = '#f48686' #'#ff5050'
                
            self.canvas.create_rectangle(
                pastX
                ,self.baseLine-(hours-walks)*self.hourHeight
                ,pastX+dayWidth
                ,self.baseLine-hours*self.hourHeight
                ,fill=wfill
                ,width=0
                )

    def drawQuotaLines(self):
        for k in range(1,4):
            self.canvas.create_line(
                (0
                ,self.baseLine-3*k*self.hourHeight-1
                ,self.scrollWidth
                ,self.baseLine-3*k*self.hourHeight-1
                )
                ,fill='white', dash=(4,4)
                )
            self.canvas.create_line(
                (0
                ,self.baseLine+3*k*self.cHourHeight+self.botSep
                ,self.scrollWidth
                ,self.baseLine+3*k*self.cHourHeight+self.botSep
                )
                ,fill='white', dash=(4,4)
                )

    def makeSlots(self):
        #dayWidth = (self.width-self.leftOffset-self.rightOffset)
        #dayWidth /= len(self.days)
        cHours = days[0]['hours']/(1-self.factor)
        #print(cHours, dayWidth)
        
        #print(dayWidth)
        #prevMonthYear = ''
        pastX = self.leftOffset
        
        for k in range(len(days)):
            dayWidth = self.dayWidth
            day = days[k]
            #print('SLOT K',k)
            
            hours = day['hours']
            cHours += hours

            date = day['date']
            monthYear = date[date.index('-')+1:]
            if date[:2] == '1-':
                dayWidth = 2*(dayWidth//2)+1
                self.makeDayLabel(copy.deepcopy(day),pastX,dayWidth)

            if day['valid'] == True:
                fill = '#417aeb'
            else:
                fill = '#e84444' #'#f65050'
                
            self.makeSocialSlots(day,pastX,dayWidth)

            cLength = cHours*(1-self.factor)
            cFill = self.getColour(cLength)
            
            self.canvas.create_rectangle(
                pastX
                ,self.baseLine+self.botSep
                ,pastX+dayWidth
                ,self.baseLine+cHours*(1-self.factor)*self.cHourHeight
                +self.botSep
                ,fill=cFill
                ,width=0
                )
            cHours *= self.factor
            pastX += dayWidth
            #print(cLength)


        self.scrollWidth = pastX+self.rightOffset
            
        self.drawQuotaLines()
        self.canvas.tag_raise('date label')
        self.canvas.config(
            scrollregion = (0,0,self.scrollWidth,1)
            )
        self.canvas.xview('moveto',1)

def test(step=0.01,top=15):
    c = {}
    maxsteps = int(top/step)
    
    for k in range(maxsteps+1):
        length = k*step
        cll = root.getColour(length)
        if cll not in c:
            c[cll] = round(length,7)

    return(c)
		
if __name__ == '__main__':    
    root = Tk()
    root.title('Time slot history')
    root = app(root)
    #root.grid()

    #colours = test()
    #print(sorted([colours[k] for k in colours]))
    
    root.mainloop()
