from tkinter import *
from tkinter import ttk
import TimeSlot
import platform
import time

import HourLabel as HourLabel

import importlib
dk = importlib.__import__('dkinter')
render = importlib.__import__('renderer')
history = importlib.__import__('History')
CmdTypes = importlib.__import__('CmdTypes')
Q_TYPES = CmdTypes.CmdTypes


class InfoBox(Frame):
    def __init__(self, master, cmdWriter):
        Frame.__init__(self, master)
        self.cmdWriter = cmdWriter
        self.hideIcon = None

        self.hourListWidth = None
        self.hourListUpdated = False
        self.lblWidth = None

        self.date = None
        self.lockDay = None
        self.currentDay = None
        self.lastActiveID = None
        self.activeSlot = None

        self.datefont = ("Ubuntu", 16)
        self.commentsFont = ('Ubuntu', 14)
        if platform.system() == "Linux":
            self.datefont = ('Anson', 16, 'bold')
            self.commentsFont = ('Anson', 14, 'bold')

        self.make()

        self['bg'] = 'white'
        self.grid(sticky='nsew', padx=25, pady=30)

    def loadIcons(self, master):
        if self.hideIcon is None:
            self.hideIcon = HideMenuIcon(self, master)

        return (self.hideIcon,)

    def onMouseWheel(self,event):
        #print(str(self.hourList))
        self.hourList.onMouseWheel(event)

    def gridHourList(self, show=True):
        self.rowconfigure(200, weight=1)
        hourListWidth = self.hourListWidth
        if hourListWidth is None:
            hourListWidth = 1

        if show is True:
            self.hourList.grid(
                row=200, column=100, sticky='nsw', pady=(15, 0),
                padx=0
            )

    def make(self):
        self.header = Frame(self, bg='white')
        self.header.grid(row=0, column=100, sticky='ew', padx=(10, 0))
        self.dateLbl = Label(
            self.header, text='27-7-2016', fg='grey42'
            , bg='white', font=self.datefont
            )
        self.dateLbl.grid(column=100, sticky='w')
        self.debtLbl = Label(
            self.header, text='0', fg='grey42'
            , bg='white', font=('Anson',12)
            )
        self.debtLbl.grid(row=0, column=200, sticky='w', padx=(10, 0))

        self.midBuffer = Frame(self)
        self.midBuffer.grid(row=0, column=250, sticky='ew')
        self.header.columnconfigure(250, weight=1)

        self.addBttn = dk.Button(
            self.header, text='✛', fg='grey42', bg='white',
            font=self.datefont, hoverFg='#95b3ef', pressFg='#417aeb',
            onRelease=self.slotRegister
            )
        self.enableAddButton(True)
        
        self.hourList = dk.WidgetList(self)
        #self.slotEditor = SlotEditor(self)
        self.gridHourList(True)

        self.commentWrapper = Frame(self, bg='white')
        self.commentBox = Frame(self.commentWrapper, bg='grey82')
        self.commentWhite = Frame(self.commentBox, bg='white')
        self.comments = Text(
            self.commentWhite, width=20, height=3, bd=2,
            background='white', relief='flat', font=self.commentsFont,
            fg='grey32', highlightcolor='white',
            selectbackground='grey32', highlightthickness=0
            )
        self.comments.grid(
            row=100, column=100, padx=3, pady=3, sticky='nsew'
            )
        #self.rowconfigure(100, weight=1)
        #self.commentBox.columnconfigure(100, weight=1)

        self.commentWhite.grid(
            padx=2, pady=2, row=100, column=100, sticky='nsew'
            )
        self.commentBox.grid(row=100,column=100,sticky='ew')
        self.commentWrapper.columnconfigure(100, weight=1)
        self.commentBox.columnconfigure(100, weight=1)
        self.commentWhite.columnconfigure(100, weight=1)
        
        self.scrollComment = ttk.Scrollbar(
            self.commentWrapper, command=self.comments.yview
            )
        self.comments.config(
            yscrollcommand=self.scrollComment.set
            )
        self.scrollComment.grid(
            row=100, column=200, sticky='nse',
            padx=(10, 0)
            )
        self.commentWrapper.grid(
            row=300,column=100, pady=(14, 0), sticky='ew'
            )

        self.preload()

    def enableAddButton(self, enable=True):
        if enable:
            self.addBttn.grid(
                row=0, column=300, sticky='e', padx=(0, 40)
            )
        else:
            self.addBttn.grid_forget()

    def forcePopulate(self, *args, **kwargs):
        self.date = None
        self.activeSlot = None
        self.lastActiveID = None
        self.currentDay = None

        self.populate(*args, **kwargs)
        self.update_idletasks()

    def slotRegister(self, event):
        """
        epochDays, stamp, origin, title, duration,
        surplus, saved, ordering
        day, stamp, title, duration,
        surplus, saved, ordering
        :param event:
        :return:
        """

        self.cmdWriter({
            'cmd': Q_TYPES.CREATE_SLOT, 'callback': self.slotOnAdded,
            'day': self.currentDay, 'stamp': None, 'title': 'test',
            'duration': 3601, 'surplus': 0, 'saved': False,
            'ordering': None
        })

    def slotOnAdded(self, data):
        slot = data['payload']
        day = data['request']['day']
        slot.bind(self.currentDay)

        if self.currentDay != day:
            return

        # self.currentDay.addDay(slot)
        length = len(self.currentDay)
        self.slotLoad(length, self.currentDay, slot)
        self.setListUpdate()

        """
        self.cmdWriter.put({
            'cmd': Q_TYPES.CREATE_SLOT, 'day': self.currentDay,
            'callback': self.slotOnAdd
        })
        """

    def setActive(self, hourLabel, slotInfo):
        if self.activeSlot == HourLabel:
            print("SAME SLOT PRESS")
            return

        if self.activeSlot is not None:
            # print(hourLabel.ID, "ACTIVE DEATIVE")
            self.activeSlot.makeInactive()
            #print("MAKE INACTIVE")

        self.hourList.update()
        self.lastActiveID = hourLabel.ID
        self.activeSlot = hourLabel
        self.activeSlot.setActive()

    def setInactive(self, hourLabel=None):
        # print("HLABEL", hourLabel)
        if hourLabel is None:
            hourLabel = self.activeSlot

        assert hourLabel == self.activeSlot
        self.hourList.update()
        self.activeSlot.makeInactive()
        self.lastActiveID = None
        self.activeSlot = None

    def preload(self):
        # load dummy data to resize InfoBox
        day = history.Day('1-1-1970', [], 'F')
        slot = history.TimeSlot(
            ID=1, parentDay=day, name='test',
            duration=1, surplus=1, tieToParent=True
        )

        listItem = self.slotLoad(0, day, slot)
        listItem.frame.makeInactive()

    def loadDebtLbl(self, day=None):
        if day is None:
            day = self.currentDay

        debtStr = str(round(day.getDebtHours(), 2))

        if day.getDebt() > 0:
            debtColor = '#f44034'
        elif day.getDebt() < 0:
            debtColor = '#3d71ff'
        else:
            debtColor = "grey32"

        self.debtLbl.config(text=debtStr, fg=debtColor, anchor='n')

    def populate(self, day, lock=False):
        if day is None:
            if self.lockDay is not None:
                day = self.lockDay
            else:
                return
                #raise ValueError("GOT NO DAY")

        self.gridHourList(show=True)
        self.imageCache = []
        
        if day == None:
            day = self.lockDay
        elif lock == True:
            self.lockDay = day

        self.currentDay = day
        #if self.lockDay == None and self.day
                
        if day.date != self.date:
            self.date = day.date
            self.dateLbl.config(text=day.date.replace('-', '/'))
            self.loadDebtLbl(day)
            self.hourList.forgetAll()

            slots = day.getSlots()
            for k in range(len(slots)):
                slot = slots[k]
                listItem = self.slotLoad(k, day, slot)

                if day.editable and self.lastActiveID == slot['ID']:
                    # print("MATCHES", listItem.frame)
                    self.activeSlot = listItem.frame
                    self.activeSlot.setActive()
                    # listItem.frame.onPress()

            if self.activeSlot is not None:
                # print("ACTIVE SLOT", self.activeSlot)
                if self.activeSlot.ID != self.lastActiveID:
                    self.activeSlot.makeInactive()

            self.hourList.update()
            self.comments.delete('0.0', END)
            self.comments.insert(END, '\n'.join(day.reasons))

        self.enableAddButton(enable=day.editable)

    def onSlotEdit(self, payload):
        callback = None
        if 'callback' in payload:
            callback = payload['callback']

        print("CAPAYLOAD", payload)
        payload['callback'] = lambda *args, **kwargs: (
            self.onSlotEditDone(*args, callback=callback, **kwargs)
        )

        self.cmdWriter(payload)

    def onSlotEditDone(self, *args, callback=None, **kwargs):
        if callback is not None:
            callback(*args, **kwargs)

        # print("DEBT LOAD", self.currentDay.getDebtHours())
        self.setListUpdate()
        self.loadDebtLbl()

    def slotLoad(self, index, day, slot):
        listItem, isNew = self.hourList.makeOrAcquire(index)
        # print("LISTITEM", listItem, isNew)

        if isNew or not hasattr(listItem, 'frame'):
            # print("EDITABEL", day.editable)
            slotFrame = HourLabel.HourLabel(
                listItem, selectable=day.editable,
                slotInfo=slot, cmdWriter=self.onSlotEdit,
                infoBox=self
            )

            slotFrame.setOnResize(self.setListUpdate)
            slotFrame.setOnClose(self.setInactive)
            slotFrame.setOnPress(self.setActive)

            if self.lblWidth is None:
                # print("LBLASD")
                slotFrame.nameLabel.update_idletasks()
                # self.lblWidth = frame.winfo_width()
                self.lblWidth = slotFrame.nameLabel.winfo_width()
                # self.comments.config(width=self.lblWidth)
                print("LBLWIDTH", self.lblWidth)

            slotFrame.setWrapLength(self.lblWidth)
            listItem.frame = slotFrame

            if self.hourListWidth is None:
                self.update_idletasks()
                width = self.winfo_width()

                if self.winfo_width() > 1:
                    self.hourListWidth = width

        else:
            listItem.remember()
            listItem.frame.loadSlotInfo(
                slot, selectable=day.editable
            )

        return listItem

    def setListUpdate(self):
        self.hourList.update()

"""
python class should define single icon, pass from frame
class to pyTracker instance. frame class could call master
(which would be pyTracker) method to add icon, and the method
would redirect to menubar
"""


class HideMenuIcon(dk.Button):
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
            , font=('Anson', 16, 'bold'), fg='grey32'
            , highlightcolor='white', bg='white'
            , hoverFg='#1b9eea', pressFg='#417aeb'
            , text='⮞'

            , onRelease=self.toggleHider
        )

        #self.parent.bind('<ButtonRelease-1>', self.toggleHider)
        self.toggleHider()
        self.grid(
            row=100, column=self.menu.acquireColumn(self)
            , sticky='se', padx=(0, 10)
        )

    def toggleHider(self, *args):
        if self.getText() == '⮜':
            self.config(text = '⮞')
            self.onHide(False)
        else:
            self.config(text = '⮜')
            self.onHide(True)

    def onHide(self,hide):
        if hide == True:
            self.origin.grid_remove()
            self.pyTracker.midline.grid_remove()
        else:
            self.origin.grid()
            self.pyTracker.midline.grid()
