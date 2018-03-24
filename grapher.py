from tkinter import *
from tkinter import ttk

import copy
import platform
import importlib

dk = importlib.__import__('dkinter')
#txtHistory = importlib.__import__('history parser 0-02')

def hexToRgb(value):
    value = value.lstrip('#')
    lv = len(value)
    return tuple(
        int(value[i:i + lv // 3], 16) for i in range(0, lv, lv // 3)
        )

def rgbToHex(rgb):
    rgb = tuple([int(value) for value in rgb])
    return '#%02x%02x%02x' % rgb

class histGraph(Frame):
    def __init__(self, master):
        Frame.__init__(self, master)
        self.refreshIcon = None

        self.width = 1000
        self.height = 450
        self.baseLine = 320
        self.leftOffset = 50
        self.rightOffset = 50
        self.hourHeight = 20
        self.zeroHeight = 0.25
        self.cHourHeight = 10
        self.dayWidth = 4
        self.botSep = 5
        self.scrollWidth = 0
        self.dateLblSep = 6
        self.dateLblHeight = 12
        self.dateLblBuffer = 5

        self.onMasterHover = lambda *args:None
        self.onMasterClick = lambda *args:None

        self.factor = 0.88
        self.cTotal = 1
        self.days = None

        self.begin = 0
        self.mid = self.width/2
        self.end = self.width
        self.scrollState = 'end'
        self['bg'] = 'white'

        self.updatable = True

        """
        self.master.overrideredirect(True)
        self.master.geometry("{0}x{1}+0+0".format(
            self.winfo_screenwidth()
            ,self.winfo_screenheight())
        )
        """

        #self.master.state('zoomed') #ohhh very nice!
        #self.master.attributes("-fullscreen", True)
        #self.master.resizable(False,False)
        self.make()
        self.loop()
        #self.pack(expand=True, fill='both')
        self.grid()

    def loadIcons(self, master):
        if self.refreshIcon == None:
            self.refreshIcon = RefreshMenuIcon(self, master)

        return (self.refreshIcon,)

    def loop(self):
        if self.scrollState == 'end':
            self.canvas.xview_moveto(1)

        #elif self.scrollState == 'begin':
        #    self.canvas.xview_moveto(0)
        self.after(20, self.loop)

    def make(self):
        #width = self.width
        #height = self.height
        #self.canvasHolder = Frame(self)

        self.canvasFrame = Frame(self,bg='white')
        self.canvasFrame.bind("<Configure>",self.resize)
        self.canvasFrame.grid(row=100,column=100,sticky='nsew')
        self.columnconfigure(100,weight=1)
        self.rowconfigure(100,weight=1)

        self.canvas = Canvas(
            self.canvasFrame #, width=self.width, height=self.height
            ,bg='white', highlightthickness=0, height=self.height
            )
        #self.bind_all('<MouseWheel>',self.onMouseWheel)
        self.canvas.grid(row=100,column=100,sticky='nsew')
        self.canvasFrame.columnconfigure(100,weight=1)

        self.canvas.bind('<Leave>', self.onCnvLeave)
        self.canvas.bind('<Motion>', self.onCnvEnter)
        self.canvas.bind('<ButtonPress-1>', self.onCnvPress)
        #self.canvas.bind('<Motion>', self.onCnvEnter)
        #self.xview('moveto',1)

    def reset(self):
        self.canvas.delete('all')

    def setScrollBar(self,scrollbar):
        self.canvas.config(
            xscrollcommand=scrollbar.set
            )
        scrollbar.config(
            command=self.xview
            )

    def xview(self,*args,**kwargs):
        """
        grapher 0-13 update:
        ----------------------------
        When graph is heavily populated, xview calls
        lags moderately
        """
        
        self.canvas.xview(*args,**kwargs)
        self.begin = self.canvas.canvasx(0)
        self.mid = self.begin+self.width/2
        self.end = self.begin+self.width

        if self.end == self.scrollWidth:
            self.scrollState = 'end'
        elif self.begin == 0:
            self.scrollState = 'begin'
            #print('BEGIn')
        else:
            self.scrollState = 'mid'
            
        #print(self.canvas.canvasx(0),*args,**kwargs)

    def movetoPixels(self,scroll_x):
        oldincx = self.canvas["xscrollincrement"]
        #oldincy = self.canvas["yscrollincrement"]
        self.canvas["xscrollincrement"] = 1
        #self.canvas["yscrollincrement"] = 1
        self.canvas.xview_moveto(0.0)
        #self.canvas.yview_moveto(0.0)
        self.canvas.xview_scroll(int(scroll_x)+1, UNITS)
        #self.canvas.yview_scroll(int(scroll_y)+1, UNITS)
        self.canvas["xscrollincrement"] = oldincx
        #self.canvas["yscrollincrement"] = oldincy
        
    def resize(self,event):
        #self.update_idletasks()
        #width = self.canvasFrame.winfo_width()
        #height = self.canvasFrame.winfo_height()
        self.width = event.width
        #self.height = event.height

        #self.canvas.config(width=self.width)
        #self.canvas.update_idletasks()
        self.begin = self.canvas.canvasx(0)
        self.end = self.begin+self.width
        #print(event.x_root)
        #cond1 = self.end >= self.scrollWidth
        #cond2 = self.begin == 0

        #m = 'meh'
        if self.scrollState == 'end':
            self.canvas.xview_moveto(1)
            #self.canvas.update_idletasks()
            self.mid = self.begin+self.width/2
        elif self.scrollState == 'begin':
            self.canvas.xview_moveto(0)
            #print('b')
            #self.canvas.update_idletasks()
            self.mid = self.begin+self.width/2
        else:
            self.movetoPixels(self.mid-event.width/2)
            #self.canvas.update_idletasks()
            #self.begin = self.canvas.canvasx(0)

        #self.canvas.update_idletasks()
        #print(self.begin,self.mid,self.end,self.scrollState)
        #print(width,height)

    def onMouseWheel(self,event):
        # event.delta equantion is not cross-platform
        if self.scrollWidth > self.width:
            self.xview("scroll",event.delta//120,"units")
            #print(self.canvas.canvasx(0))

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
        date = day.date
        #print('INDEX DAY',days.index(day),k,date)
        dayWidth = 2*(self.dayWidth//2)+1
        monthYear = date[date.index('-')+1:]
        index = self.days.index(day)
        hours = day.getHours()

        #print('INDEX DAY',index,k,date)
            
        self.canvas.create_text(
            (pastX+(0.5*dayWidth)//1
             ,self.baseLine-self.dateLblHeight*self.hourHeight
             -self.dateLblBuffer
            )
            ,text=monthYear, fill='grey32'
            ,font=('Anson', 15), tags=('date label',)
            ,anchor='s'
            )
        self.canvas.create_line(
            (pastX+(0.5*dayWidth)//1
             ,self.baseLine-self.dateLblHeight*self.hourHeight
             ,pastX+(0.5*dayWidth)//1
             ,self.baseLine-max(
                 hours*self.hourHeight
                 ,self.dateLblBuffer
                 )
             -self.dateLblSep
            )
            ,fill='grey82', tags=('date label',)
            )

    def makeDayTag(self,date):
        return('date:'+date) 

    def drawNormalSlots(self,day,pastX,dayWidth):
        #print(pastX,dayWidth)
        hours = day.getHours()
        socialised = day.getSocialisedTime()
        #hours -= walks

        if day.getValid() == True:
            fill = '#417aeb'
        else:
            fill = '#e84444' #'#f65050'

        height = hours*self.hourHeight
        # when hours/hourHeight == 0
        if self.zeroHeight < 1:
            zeroHeight = self.zeroHeight*self.hourHeight
        else:
            zeroHeight = 0

        height = max(height, zeroHeight)
        dateTag = self.makeDayTag(day.date)
        
        rect = self.canvas.create_rectangle(
            pastX
            ,self.baseLine
            ,pastX+dayWidth
            ,self.baseLine-height
            ,fill=fill
            ,width=0
            ,tags=(dateTag,'normal')
            )

        #self.canvas.tag_bind(rect, '<ButtonPress-1>', self.onCnvEnter)

        if socialised != 0:
            if day.getValid() == True:
                wfill = '#95b3ef' #'#6699FF'
            else:
                wfill = '#f48686' #'#ff5050'
                
            lightrect = self.canvas.create_rectangle(
                pastX
                ,self.baseLine-(hours-socialised)*self.hourHeight
                ,pastX+dayWidth
                ,self.baseLine-hours*self.hourHeight
                ,fill=wfill
                ,width=0
                ,tags=(dateTag,'socialised')
                )
            
            """
            self.canvas.tag_bind(
                lightrect, '<ButtonPress-1>', self.onCnvEnter
                )
            """

        #print(dateTag)

    def acquireTag(self,x):
        IDs = self.canvas.find_overlapping(
            x, self.baseLine
            ,x+1, self.baseLine-1
        )

        #print(IDs)
        if len(IDs) == 0: return
        date = None

        for ID in IDs:
            if date != None: break
            tags = self.canvas.gettags(ID)
            
            for tag in tags:
                if tag[:5] == 'date:':
                    date = tag[5:]
                    break

        day = self.days[date]
        return(day)

    def onCnvLeave(self,event):
        if platform.system() == "Windows":
            self.onMasterHover(None)

    def onCnvEnter(self, event):
        if platform.system() == "Windows":
            self.updateDayDisplay(event)

    def updateDayDisplay(self, event):
        self.updatable = False

        print("CANV", event.x)
        self.canvas.update_idletasks()
        canvasx = self.canvas.canvasx(event.x)
        day = self.acquireTag(canvasx)
        self.onMasterHover(day)

        """
        #assert len(ID) <= 1

        if 1: #len(ID) == 1:
            ID = ID[0]

            tags = self.canvas.gettags(ID)
            for tag in tags:
                if tag[:5] == 'date:':
                    date = tag[5:]

            day = self.days[date]
            self.onMasterClick(day)
        """

        self.updatable = True


    def onCnvPress(self,event):
        self.canvas.update_idletasks()
        canvasx = self.canvas.canvasx(event.x)
        day = self.acquireTag(canvasx)
        self.onMasterClick(day)
                
    def drawQuotaLines(self):
        for k in range(1,5):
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

    def drawCummulative(self,cHours,cTotal,pastX):
        cLength = cHours/cTotal
        cFill = self.getColour(cLength)

        dayWidth = 2*(self.dayWidth//2)+1        

        self.canvas.create_rectangle(
            pastX
            ,self.baseLine+self.botSep
            ,pastX+dayWidth
            ,self.baseLine+self.cHourHeight*cLength
            +self.botSep
            ,fill=cFill
            ,width=0
            )

    def getCTotal(self,k):
        cTotal = (1-self.factor**(k+1))/(1-self.factor)
        return(cTotal)

    def drawDebtLines(self,debtCoords):
        self.canvas.create_rectangle(
            (
            self.leftOffset,
            self.baseLine,
            self.scrollWidth,
            self.baseLine+self.botSep
            )

            ,fill='white'
            ,width=0
            ,tags=('white_gap',)
        )

        #print(debtCoords[::2]
        self.canvas.create_line(
            debtCoords
            ,fill='grey32'
            #self.getColour((maxDebt-abs(day.debt))/20)
            ,width=3
            #,joinstyle='round'
            #,smooth=True
            ,stipple='gray25'
            ,tags=('debt_line',)
            )
        self.canvas.create_line(
            debtCoords
            ,fill='grey32'
            #self.getColour((maxDebt-abs(day.debt))/20)
            ,width=3
            #,joinstyle='round'
            #,smooth=True
            ,stipple='gray75'
            ,tags=('debt_line2',)
            )

        #self.canvas.tag_lower('white_gap')
        self.canvas.tag_lower('debt_line2')
    
    def makeSlots(self,days):
        self.days = days
        cTotal, cHours = 0, 0
        pastX = self.leftOffset

        pastDebt = 0
        debtStarted = False
        maxDebt = max([abs(day.debt) for day in self.days])
        debtCoords = []
        print(maxDebt)

        scaleFactor = self.baseLine/maxDebt
        print("SCALE FACTER", scaleFactor)
        
        for k in range(len(self.days)):
            cTotal += self.factor**k
            dayWidth = self.dayWidth
            day = self.days[k]
            #print('SLOT K',day)
            
            hours = day.getHours()
            if day.getValid() != None:
                cHours += hours

            date = day.date
            monthYear = date[date.index('-')+1:]
            if date[:2] == '1-':
                dayWidth = 2*(dayWidth//2)+1
                self.makeDayLabel(day,pastX)

            if day.getValid() == True:
                fill = '#417aeb'
            else:
                fill = '#e84444' #'#f65050'
                
            self.drawNormalSlots(day,pastX,dayWidth)            
            self.drawCummulative(cHours,cTotal,pastX)
            #print(cHours/cTotal)
            #self.drawDebt(maxDebt,day.debt,pastX)
            #self.drawCummulative(cHours,cTotal,pastX)

            if debtStarted == True:
                dd = 2*(self.dayWidth//2)+1
                #print(day.debt)
                debtCoords += [
                    pastX+dd
                    ,self.baseLine-day.debt*scaleFactor
                    +self.botSep/2
                    ]

            #print(day.debt)
            #print(cHours/cTotal)
            cHours *= self.factor
            pastX += dayWidth
            if day.debt != 0: debtStarted = True
            
            pastDebt = day.debt

        """
        self.canvas.create_line(
            debtCoords
            ,fill='white'
            ,width=10
            ,tags=('white_sep',)
        )
        """

        self.scrollWidth = pastX+self.rightOffset

        self.drawDebtLines(debtCoords)    
        self.drawQuotaLines()
        
        self.canvas.tag_raise('date label')
        print(self.scrollWidth)
        self.canvas.config(
            scrollregion = (
                0,0,max(self.scrollWidth,self.width),1
                )
            )
        self.canvas.xview('moveto',1)


"""
python class should define single icon, pass from frame
class to pyTracker instance. frame class could call master
(which would be pyTracker) method to add icon, and the method
would redirect to menubar
"""
class RefreshMenuIcon(dk.Button):
    def __init__(self, origin, pyTracker):
        """
        widget made in response Frame, passed to menu?

        origin in this case would be widget that menu icon
        widget's activity response is directed to
        """
        self.origin = origin
        self.pyTracker = pyTracker
        self.menu = None

    def load(self, menu):
        self.menu = menu

        dk.Button.__init__(
            self, self.menu
            , font = ('Anson', 16, ''), fg = 'grey32'
            , highlightcolor = 'white', bg = 'white'
            , hoverFg = '#1b9eea', pressFg = '#417aeb'
            , text = "↻"

            , onRelease = self.onRefresh
        )

        self.grid(
            row = 100, column = self.menu.acquireColumn(self)
            , sticky='se', padx=(0, 10)
        )

    def onRefresh(self, event):
        print(event)
        self.pyTracker.txtHistory.read()
        print(self.pyTracker.txtHistory.filename)
        self.origin.reset()
        self.origin.makeSlots(self.pyTracker.txtHistory)
        self.pyTracker.refreshInfoBox()
        print("REFRESH")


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
    """
    [0.0, 0.88598, 1.68069, 2.40119, 3.06017, 3.66731,
    4.23018, 4.75479, 5.24602, 5.46097, 6.00092, 6.66672,
    7.51181, 8.62786, 10.19047, 12.60112]
    """
    root = Tk()
    root.title('Productivity tracker v2.11')
    root = histGraph(root)

    colours = test()
    print(sorted([colours[k] for k in colours]))
    
    root.mainloop()
