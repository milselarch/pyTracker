from tkinter import *
from tkinter import ttk
from tkinter import messagebox

import time
import copy
import platform
import datetime
import requests
import CmdTypes
import History
import HistBar
import ErrorWindow
import urllib3

import importlib

QTYPES = CmdTypes.CmdTypes

dk = importlib.__import__('dkinter')
SettingsBox = importlib.__import__('SettingsBox')


def hexToRgb(value):
    value = value.lstrip('#')
    lv = len(value)
    return tuple(
        int(value[i:i + lv // 3], 16) for i in range(0, lv, lv // 3)
        )


def rgbToHex(rgb):
    rgb = tuple([int(value) for value in rgb])
    return '#%02x%02x%02x' % rgb


class HistGraph(Frame):
    def __init__(self, master, pyTracker=None):
        Frame.__init__(self, master)
        if pyTracker is None:
            pyTracker = master

        self.pyTracker = pyTracker
        self.settingsIcon = None
        self.refreshIcon = None
        self.histBars = []

        self.width = 1200
        self.height = 490
        self.baseLine = 330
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

        self.onMasterHover = lambda *args: None
        self.onMasterClick = lambda *args: None

        self.factor = 0.88
        self.cTotal = 1

        self.lastCovered = -1
        self.coverReqOngoing = False
        self.lastConnected = -1
        self.connectReqOngoing = False
        self.maxDebt = None
        self.days = None

        self.begin = 0
        self.mid = self.width / 2
        self.end = self.width
        self.scrollState = 'end'
        self.loading = False
        self.lastUpdate = 0
        self['bg'] = 'white'

        self.deferRender = False
        self.updatable = True
        self.font = 'Anson'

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

    def isLoading(self):
        return self.loading

    def loadIcons(self, master):
        if self.refreshIcon is None:
            self.refreshIcon = RefreshMenuIcon(self, master)
        if self.settingsIcon is None:
            self.settingsIcon = SettingsMenuIcon(self, master)

        return self.settingsIcon, self.refreshIcon

    def needsInitCover(self):
        return self.lastCovered == -1 and not self.coverReqOngoing

    def needsInitConnect(self):
        return (
            self.lastConnected == -1
            and not self.connectReqOngoing
        )

    def loop(self):
        poll_delay = 5
        if self.scrollState == 'end':
            self.canvas.xview_moveto(1)

        empty = self.pyTracker.isWriteQueueEmpty()
        time_passed, authenticated, clockNow = -1, None, None
        pollable = True

        isDatabaseLoaded = False
        if self.days is not None:
            isDatabaseLoaded = self.days.isDatabaseLoaded()

        if not empty:
            # print('QUEUE NOTEMPTY')
            pollable = False
        elif self.days is None:
            # print('DAYS ISEMPTY')
            pollable = False
        elif self.loading:
            # print('GRAPHER LOADING')
            pollable = False
        elif self.days.getLoadType() != 'database':
            # print('TEXTDATA LAODED')
            pollable = False
        elif self.coverReqOngoing or self.connectReqOngoing:
            pollable = False
        else:
            clockNow = time.perf_counter()
            authenticated = self.days.isAuthenticated()
            time_passed = clockNow - self.lastUpdate
            # print(f"AUTH {authenticated}", time_passed)

        if isDatabaseLoaded:
            if self.needsInitCover():
                # print('NEEDS INIT CPVER')
                self.putCoverTxRequest()
                pollable = False
            elif self.needsInitConnect() and authenticated:
                # print('NEEDS UPDATE COVER')
                self.putPingOrUpdateRequest()
                pollable = False
        else:
            # print('DATABASE NOT LOADED')
            pollable = False

        if time_passed < poll_delay:
            # print('TIME-INSUFF', time_passed, poll_delay)
            pollable = False

        if pollable:
            if self.isNewDay():
                self.pyTracker.loadGraph()
            elif self.lastConnected > self.lastCovered:
                # print('PUT COVER REQUEST')
                self.putCoverTxRequest()
            elif not authenticated:
                # print('PUT COVER REQUEST')
                self.putCoverTxRequest()
            else:
                # print('PUT UPDATE REQUEST')
                self.putPingOrUpdateRequest()

            self.lastUpdate = clockNow

        return self.after(200, self.loop)

    def isNewDay(self):
        lastBar = self.histBars[-1]
        lastDt = lastBar.day.getDatetime()
        currentDt = datetime.datetime.now()
        timePassed = (currentDt - lastDt).total_seconds()
        if timePassed > 3600 * 22:
            return True

        return False

    def putCoverTxRequest(self):
        assert not self.coverReqOngoing
        self.coverReqOngoing = self.master.putRequest({
            'cmd': QTYPES.UPDATE_TRANSACTIONS,
            'callback': self.onUpdateTransactions
        }, True)

    def putPingOrUpdateRequest(self):
        assert not self.connectReqOngoing
        assert not self.deferRender
        # print('PING POTATO')

        reqAccepted = self.master.putRequest({
            'cmd': QTYPES.SERVER_PING_OR_UPDATE,
            'callback': self.onServerRespond
        }, True)

        self.connectReqOngoing = reqAccepted
        self.deferRender = reqAccepted

    def onUpdateTransactions(self, data):
        # print("TXS-COVERED")
        self.coverReqOngoing = False
        self.lastCovered = time.perf_counter()

    def onServerRespond(self, data):
        self.deferRender = False
        self.connectReqOngoing = False
        CONN_ERROR = requests.exceptions.ConnectionError
        MAX_RETRY_ERROR = urllib3.exceptions.MaxRetryError

        if not data['error'] is False:
            error = data['error']
            print(f'SERVER ERROR {error}')

            if isinstance(error, History.TxMismatchError):
                resync = messagebox.askretrycancel(
                    "Transaction Mismatch Error!",
                    "Transactions mismatch, resync all?"
                )

                if resync:
                    self.master.putRequest({
                        'cmd': QTYPES.RESYNC_ALL,
                        'callback': self.onResyncAll
                    }, False)

                return

            self.days.logout()
            self.settingsBox.logoutFully()

            if isinstance(error, CONN_ERROR):
                messagebox.showerror(
                    "Connection Failed",
                    "No connection could be made to the server"
                )
            elif isinstance(error, MAX_RETRY_ERROR):
                messagebox.showerror(
                    "Connection Retries Failed",
                    "Connection retries failed to connect to server"
                )

            else:
                # messagebox.showerror("Connect Error!", data)
                ErrorWindow.ErrorWindow(
                    self, error=error, pyTracker=self.pyTracker
                )

            return

        # print("PING RESP", data)
        self.lastConnected = time.perf_counter()
        payload = data['payload']

        if payload is False:
            # print('HIST LOGOUT')
            return self.settingsBox.logoutFully()

        needsRerender, hasMixedTxs, txCount = payload
        if sum(txCount) == 0:
            print('PING REMPTY', time.time())
            return

        print("PING-RESPOND", needsRerender, hasMixedTxs, txCount)

        if self.histRangeNeedsRefresh():
            self.reload()
        else:
            localNum, remoteNum = txCount
            refreshInfoBox = remoteNum > 0
            print('DEFER', needsRerender, hasMixedTxs)
            self.makeDeferredRefresh(refreshInfoBox)

        """
        if hasMixedTxs is True:
            self.master.loadGraph()
        elif self.histRangeNeedsRefresh():
            self.reload()
        else:
            # print('HIST DEFERRED')
            self.makeDeferredRefresh()
        """

    def onResyncAll(self, data):
        self.lastConnected = time.perf_counter()
        self.master.loadGraph()

        if not data['error'] is False:
            self.days.logout()
            self.settingsBox.logoutFully()
            messagebox.showerror("Resync Error!", data)

    def make(self):
        #width = self.width
        #height = self.height
        #self.canvasHolder = Frame(self)

        self.canvasFrame = Frame(self, bg='white')
        self.canvasFrame.bind("<Configure>", self.resize)
        self.canvasFrame.grid(row=100, column=100, sticky='nsew')
        self.columnconfigure(100, weight=1)
        self.rowconfigure(100, weight=1)

        self.settingsBox = SettingsBox.SettingsBox(
            self, self.pyTracker, history=self.days
        )

        self.settingsDisplay(False)

        self.canvas = Canvas(
            self.canvasFrame, bg='white', highlightthickness=0,
            height=self.height
            )
        #self.bind_all('<MouseWheel>',self.onMouseWheel)
        self.canvas.grid(row=100,column=100,sticky='nsew')
        self.canvasFrame.columnconfigure(100,weight=1)

        self.canvas.bind('<Leave>', self.onCnvLeave)
        self.canvas.bind('<Motion>', self.onCnvEnter)
        self.canvas.bind('<ButtonPress-1>', self.onCnvPress)
        #self.canvas.bind('<Motion>', self.onCnvEnter)
        #self.xview('moveto',1)

    def settingsDisplay(self, display=True):
        print('SETTINGS DISPLAY', display)

        if display is True:
            self.settingsBox.grid(row=100, column=100)
        else:
            self.settingsBox.grid_forget()

    def hideSettings(self):
        self.settingsBox.grid_forget()

    def reset(self):
        self.canvas.delete('all')

    def setScrollBar(self,scrollbar):
        self.canvas.config(
            xscrollcommand=scrollbar.set
        )
        scrollbar.config(
            command=self.xview
        )

    def xview(self, *args, **kwargs):
        """
        grapher 0-13 update:
        ----------------------------
        When graph is heavily populated, xview calls
        lags moderately
        """

        #print("SCROLL")
        self.canvas.xview(*args, **kwargs)
        self.begin = self.canvas.canvasx(0)
        self.mid = self.begin+self.width / 2
        self.end = self.begin+self.width

        if self.end == self.scrollWidth:
            self.scrollState = 'end'
        elif self.begin == 0:
            self.scrollState = 'begin'
            #print('BEGIn')
        else:
            self.scrollState = 'mid'
            
        #print(self.canvas.canvasx(0),*args,**kwargs)

    def movetoPixels(self, scroll_x):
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
        
    def resize(self, event):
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
            self.mid = self.begin + self.width/2
        else:
            self.movetoPixels(self.mid-event.width/2)
            #self.canvas.update_idletasks()
            #self.begin = self.canvas.canvasx(0)

        #self.canvas.update_idletasks()
        #print(self.begin,self.mid,self.end,self.scrollState)
        #print(width,height)

    def onMouseWheel(self,event):
        # event.delta equantion is not cross-platform
        #print("GRAPH SCROLLING")
        if self.scrollWidth > self.width:
            self.xview("scroll", event.delta//120, "units")
            #print(self.canvas.canvasx(0))

    def getColour(self, cLength):
        #base = 0.87854
        #if 3.1 > cLength > 3.001:
        #    cLength = 3.1
            
        base = 0.87854
        red = 255 * (base ** cLength)
        blue = 255 - 255 * (base ** cLength)
        green = 0.35 * 255

        scale = 255 / max((red, blue))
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
            colours[k] = min((colours[k], 255))
        
        #print(colours)
        colour = rgbToHex(tuple(colours))
        return colour

    def acquireTag(self,x):
        IDs = self.canvas.find_overlapping(
            x, self.baseLine, x+1, self.baseLine-1
        )

        #print(IDs)
        if len(IDs) == 0:
            return

        date = None

        for ID in IDs:
            if date != None: break
            tags = self.canvas.gettags(ID)
            
            for tag in tags:
                if tag[:5] == 'date:':
                    date = tag[5:]
                    break

        # print("ACC DATE", date)
        day = self.days[date]
        return day

    def onCnvLeave(self, event):
        self.onMasterHover(None)

    def setLoading(self):
        self.settingsIcon.disableIcon()
        self.loading = True

    def setNotLoading(self):
        self.settingsIcon.enableIcon()
        self.loading = False

    def deferSetNotLoading(self, delay=100):
        self.after(delay, self.setNotLoading)

    def onCnvEnter(self, event):
        if not self.isLoading():
            self.updateDayDisplay(event)

        """
        if platform.system() == "Windows":
            self.updateDayDisplay(event)
        """

    def updateDayDisplay(self, event):
        self.updatable = False

        #print("CANV", event.x)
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
        baseLine = self.baseLine

        for k in range(1,6):
            cHourHeight = 3 * k * self.cHourHeight
            cHourHeight += baseLine + self.botSep
            hourHeight = baseLine - 3 * k * self.hourHeight - 1

            self.canvas.create_line((
                0, hourHeight,
                self.scrollWidth, hourHeight
            ),
                fill='white', dash=(4,4),
                tags=('quota_lines',)
            )

            self.canvas.create_line((
                0, cHourHeight,
                self.scrollWidth, cHourHeight
            ),
                fill='white', dash=(4,4),
                tags=('quota_lines',)
            )

    def raiseQuotaLines(self):
        self.canvas.tag_raise('quota_lines')

    def drawDebtGap(self):
        coords = (
            self.leftOffset,
            self.baseLine,
            self.scrollWidth,
            self.baseLine + self.botSep
        )

        self.canvas.create_rectangle(
            coords, fill='white', width=0,
            tags=('white_gap',)
        )

    def getMaxDebt(self):
        debts = [abs(day.getDebt()) for day in self.days]
        self.maxDebt = 1 if len(debts) == 0 else max(debts)
        print("MAX DEBT ACQUIRED", self.maxDebt)

    def histRangeNeedsRefresh(self):
        firstHistBar = self.histBars[0]
        finalHistBar = self.histBars[-1]
        assert firstHistBar.prevHistBar is None
        assert finalHistBar.nextHistBar is None

        histFirstDayEpoch = firstHistBar.day.getEpochDays()
        histFinalDayEpoch = finalHistBar.day.getEpochDays()
        firstDayEpoch = self.days[0].getEpochDays()
        finalDayEpoch = self.days[-1].getEpochDays()

        if firstDayEpoch != histFirstDayEpoch:
            return True
        elif finalDayEpoch != histFinalDayEpoch:
            return True

        return False

    def makeDeferredRefresh(self, refreshInfoBox=True):
        self.setLoading()
        for k in range(len(self.histBars)):
            histBar = self.histBars[k]
            if histBar.needsRefresh:
                # print('REFRESH', histBar.day, len(histBar.day.timeSlots))
                histBar.refresh(resetCarries=True)

        if refreshInfoBox:
            self.pyTracker.refreshInfoBox()

        self.deferSetNotLoading()
        return False

    def reload(self):
        self.makeSlots(days=self.days, reset=True)

    def makeSlots(self, days, reset=False):
        self.setLoading()
        if reset:
            self.reset()

        del self.histBars[:]
        self.days = days
        self.settingsBox.loadHistory(self.days)
        pastX = self.leftOffset
        self.getMaxDebt()

        prevHist = None
        for k in range(len(self.days)):
            day = self.days[k]
            # print('DAY DEBT', day.date, day.debt)

            histbar = HistBar.HistBar(self, self.days, day)
            if prevHist is not None:
                prevHist.setNext(histbar)
                histbar.setPrev(prevHist)

            histbar.render()
            self.histBars.append(histbar)

            pastX += self.dayWidth
            prevHist = histbar

        self.scrollWidth = pastX + self.rightOffset
        self.drawDebtGap()
        self.drawQuotaLines()

        self.canvas.tag_raise('date label')
        graphWidth = max(self.scrollWidth, self.width)
        self.canvas.config(scrollregion=(0, 0, graphWidth, 1))
        self.canvas.xview('moveto', 1)
        # self.lastUpdate = time.time()
        self.deferSetNotLoading()


class SettingsMenuIcon(dk.Button):
    def __init__(self, origin, pyTracker):
        """
        widget made in response Frame, passed to menu?

        origin in this case would be widget that menu icon
        widget's activity response is directed to
        """
        self.origin = origin
        self.pyTracker = pyTracker
        self.showSettings = False
        self.tempDisabled = False
        self.enabled = False
        self.menu = None

        self.loadingColor = '#ff5d5d'

    def disableIcon(self):
        self.enabled = False
        self.config(state='disabled')
        # self.config(fg=self.loadingColor)

        if self.showSettings:
            self.tempDisabled = True
            self.toggle()

    def enableIcon(self):
        self.enabled = True
        self.config(state='normal')
        # self.config(fg='grey72')

        if self.tempDisabled and not self.showSettings:
            self.tempDisabled = False
            self.toggle()

    def load(self, menu):
        self.menu = menu

        dk.Button.__init__(
            self, self.menu,
            font=('Anson', 16, ''), fg='grey72',
            highlightcolor='white', bg='white',
            hoverFg='#1b9eea', pressFg='#417aeb',
            text="⚙", onRelease=self.onLoadSettings,
            disabledforeground=self.loadingColor
        )

        self.grid(
            row=100, column=self.menu.acquireColumn(self),
            sticky='se', padx=(0, 10)
        )

    def toggle(self, propagate=True):
        if self.showSettings:
            self.showSettings = False
            if propagate:
                self.origin.settingsDisplay(False)

            self.config(
                hoverFg='#1b9eea', pressFg='#417aeb',
                fg='grey72'
            )

        else:
            self.showSettings = True
            if propagate:
                self.origin.settingsDisplay(True)

            self.config(
                hoverFg='#ff9b5d', pressFg='#f44034',
                fg='grey32'
            )

    def onLoadSettings(self, event=None, propagate=True):
        if not self.enabled:
            return

        self.toggle(propagate=propagate)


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
            , font=('Anson', 16, ''), fg='grey32'
            , highlightcolor='white', bg='white'
            , hoverFg='#1b9eea', pressFg='#417aeb'
            , text="↻"

            , onRelease=self.onRefresh
        )

        self.grid(
            row = 100, column = self.menu.acquireColumn(self)
            , sticky='se', padx=(0, 10)
        )

    def onRefresh(self, event):
        if not self.pyTracker.isWriteQueueEmpty():
            self.pyTracker.putRequest({
                'cmd': QTYPES.READ, 'callback': self.reload
            })

        #self.pyTracker.txtHistory.read()

    def reload(self, data):
        self.setLoading()
        filename = self.pyTracker.ThreadHist.filename()
        filename = filename[filename.rindex('/') + 1:]
        self.pyTracker.menuFrame.setName(filename)

        self.origin.reset()
        self.origin.makeSlots(self.pyTracker.ThreadHist)
        self.pyTracker.refreshInfoBox()
        self.deferSetNotLoading()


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
    root = HistGraph(root, None)

    colours = test()
    print(sorted([colours[k] for k in colours]))
    
    root.mainloop()
