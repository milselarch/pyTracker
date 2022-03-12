from tkinter import *
from tkinter import ttk
import TimeSlot
import platform
import tkinter
import config
import time

import HourLabel as HourLabel

import importlib

dk = importlib.__import__('dkinter')
render = importlib.__import__('renderer')
History = importlib.__import__('History')
CmdTypes = importlib.__import__('CmdTypes')
Q_TYPES = CmdTypes.CmdTypes


class InfoBox(Frame):
    def __init__(
            self, master, cmdWriter, hist,
            conf=None
    ):
        Frame.__init__(self, master)
        self.cmdWriter = cmdWriter
        self.hideIcon = None

        if conf is None:
            self.conf = config.config()
        else:
            self.conf = conf

        self.history = hist
        self.commentsUpdated = False
        self.hourListWidth = None
        self.hourListUpdated = False
        self.lblWidth = None

        self.date = None
        self.lockDay = None
        self.currentDay = None
        self.lastActiveID = None
        self.activeSlot = None
        self.activeDay = None
        self.day = None

        self.isUpdating = False

        self.datefont = ("Ubuntu", 16)
        self.commentsFont = ('Ubuntu', 14)
        if platform.system() == "Linux":
            self.datefont = ('Anson', 16, 'bold')
            self.commentsFont = ('Anson', 14, 'bold')

        self.make()

        self['bg'] = 'white'
        self.grid(sticky='nsew', padx=25, pady=30)

    def isBusy(self):
        tbusy = self.master.threadHist.isBusy()
        ibusy = self.isUpdating
        return tbusy or ibusy

    def setIsUpdating(self):
        self.isUpdating = True

    def unsetIsUpdating(self):
        self.isUpdating = False

    def onHourEditDone(self, response):
        # assert self.isUpdating
        # self.isUpdating = False
        pass

    def loadIcons(self, master):
        if self.hideIcon is None:
            self.hideIcon = HideMenuIcon(self, master)

        return self.hideIcon

    def onMouseWheel(self, event):
        # print(str(self.hourList))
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
            , bg='white', font=('Anson', 12)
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
        # self.slotEditor = SlotEditor(self)
        self.gridHourList(True)

        self.commentWrapper = Frame(self, bg='white')
        self.commentsSaveBttn = dk.Button(
            self.commentWrapper, width=1, bg='white',
            onEnter=self.onCommentsEnter, onLeave=self.onCommentsLeave,
            onPress=self.onCommentsPress,
            onRelease=self.onCommentsRelease
        )

        self.commentBox = Frame(self.commentWrapper, bg='grey82')
        self.commentWhite = Frame(self.commentBox, bg='white')
        self.comments = Text(
            self.commentWhite, width=20, height=3, bd=2,
            background='white', relief='flat', font=self.commentsFont,
            fg='grey32', highlightcolor='white',
            selectbackground='grey32', highlightthickness=0,
            undo=True, autoseparators=True
        )
        self.comments.bind('<Control-y>', self.redoComments)
        self.comments.bind('<Control-a>', self.selectComments)
        self.comments.bind('<Control-v>', self.pastIntoComments)
        self.comments.bind('<KeyRelease>', self.validateComments)

        self.comments.grid(
            row=100, column=100, padx=3, pady=3, sticky='nsew'
        )
        # self.rowconfigure(100, weight=1)
        # self.commentBox.columnconfigure(100, weight=1)

        self.commentWhite.grid(
            padx=2, pady=2, row=100, column=100, sticky='nsew'
        )
        self.commentBox.grid(row=100, column=100, sticky='ew')
        self.commentsSaveBttn.grid(row=100, column=200, sticky='nsw')
        self.commentWrapper.columnconfigure(100, weight=1)
        self.commentWrapper.columnconfigure(200, weight=0)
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
            row=300, column=100, pady=(14, 0), sticky='ew'
        )

        self.preload()

    def redoComments(self, event):
        try:
            self.comments.edit_redo()
        except tkinter.TclError as e:
            pass

        return "break"

    def selectComments(self, event):
        self.comments.tag_add("sel", "1.0", "end")
        return "break"

    def pastIntoComments(self, event):
        clipboard_text = ""
        start = self.comments.index('insert')

        try:
            clipboard_text = self.clipboard_get()
        except tkinter.TclError:
            pass

        try:
            # try to replace selection with clipboard
            end = self.comments.index("sel.last")
            start = self.comments.index("sel.first")
            self.comments.replace(start, end, clipboard_text)
        except tkinter.TclError:
            # otherwise just insert clipboard text into nameEdit
            self.comments.insert(start, clipboard_text)
            self.comments.edit_modified(False)

        return "break"

    def commentsUpdate(self, enable=False):
        if self.currentDay is None:
            return

        if enable:
            self.comments.config(state='normal')
        else:
            self.comments.config(state='disabled')

        if not self.commentsUpdated:
            self.commentBox.config(bg='grey82')

    def onCommentsEnter(self, *args):
        if self.commentsUpdated:
            self.commentBox.config(bg='#f36c51')
        else:
            self.commentBox.config(bg='grey82')

    def onCommentsLeave(self, *args):
        if self.commentsUpdated:
            self.commentBox.config(bg='#ff9b5d')
        else:
            self.commentBox.config(bg='grey82')

    def onCommentsPress(self, *args):
        if self.commentsUpdated:
            self.commentBox.config(bg='#f44034')
        else:
            self.commentBox.config(bg='grey82')

    def onCommentsRelease(self, *args):
        if self.commentsUpdated:
            self.commentBox.config(bg='#f36c51')
            comments = self.comments.get('1.0', END)
            self.currentDay.setComments(comments)

            self.cmdWriter({
                'cmd': Q_TYPES.DAY_EDIT,
                'callback': self.onDayEdited,
                'day': self.currentDay
            })
        else:
            self.commentBox.config(bg='grey82')

    def onDayEdited(self, response):
        self.validateComments()

    def validateComments(self, *args):
        if self.currentDay is None:
            return
        if not self.currentDay.editable:
            return

        comments = self.comments.get('1.0', END).strip()

        if comments != self.currentDay.getComments():
            self.commentBox.config(bg='#ff9b5d')
            # hoverBg='#f36c51', pressBg='#ef583a'
            self.commentsUpdated = True
            self.commentsSaveBttn.config(
                bg='#ff9b5d', hoverBg='#f36c51', pressBg='#f44034'
            )
        else:
            self.commentsUpdated = False
            self.commentBox.config(bg='grey82')
            self.commentsSaveBttn.config(
                bg='white', hoverBg='white', pressBg='white'
            )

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
        self.activeDay = None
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

        maxIndex = self.hourList.acqWidgetCount(showForgotten=False)
        for index in range(maxIndex):
            listItem, isNew = self.hourList.makeOrAcquire(index)
            if not listItem.frame.slotInfo.saved:
                listItem.frame.onDelete(force=True)

        self.cmdWriter({
            'cmd': Q_TYPES.MAKE_SLOT, 'callback': self.slotOnAdded,
            'day': self.currentDay, 'stamp': None, 'title': 'test',
            'duration': 3601, 'surplus': 0, 'saved': False,
            'ordering': None, 'trace': True
        }, True)

    def slotOnAdded(self, data):
        slot = data['payload']
        day = data['request']['day']
        slot.bind(self.currentDay)
        print(f'SLOTONADD {slot} {slot.saved}')
        assert not slot.saved

        if self.currentDay != day:
            return

        # self.currentDay.addDay(slot)
        length = len(self.currentDay)
        self.slotLoad(length, slot)
        self.setListUpdate()

        """
        self.cmdWriter.put({
            'cmd': Q_TYPES.MAKE_SLOT, 'day': self.currentDay,
            'callback': self.slotOnAdd
        })
        """

    def setActive(self, hourLabel, slotInfo):
        if self.activeSlot == hourLabel:
            print("SAME SLOT PRESS")
            return
        elif self.activeSlot is not None:
            # print(hourLabel.ID, "ACTIVE DEATIVE")
            self.activeSlot.makeInactive()
            # print("MAKE INACTIVE")

        self.hourList.update()
        assert hourLabel.ID is not None
        self.setLastActiveID(hourLabel.ID)
        self.activeSlot = hourLabel
        self.activeDay = slotInfo.day
        self.activeSlot.setActive()

    def setLastActiveID(self, ID):
        self.lastActiveID = ID

    def setInactive(self, hourLabel=None):
        # print("HLABEL", hourLabel)
        if hourLabel is None:
            hourLabel = self.activeSlot

        assert hourLabel == self.activeSlot
        self.hourList.update()
        if self.activeSlot is not None:
            self.activeSlot.makeInactive()

        self.lastActiveID = None
        self.activeSlot = None
        self.activeDay = None

    def preload(self):
        # load dummy data to resize InfoBox
        day = History.Day(
            date='1-1-1970', reasons=[],
            valid='F', stamp=True
        )

        slot = History.TimeSlot(
            ordering=0, ID=1, parentDay=day, name='test',
            duration=1, surplus=1, tieToParent=True,
            origin=self.conf
        )

        listItem = self.slotLoad(0, slot)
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

    def refresh(self):
        # self.hourList.forgetAll()
        self.populate(self.day, ignoreDate=True)

    def populate(self, day, lock=False, ignoreDate=False):
        if day is None:
            if self.lockDay is not None:
                day = self.lockDay
            else:
                return
                # raise ValueError("GOT NO DAY")

        self.gridHourList(show=True)
        self.imageCache = []

        if day is None:
            day = self.lockDay
        elif lock is True:
            self.lockDay = day

        self.currentDay = day
        # if self.lockDay == None and self.day

        if ignoreDate or (day.date != self.date):
            self.date = day.date
            self.day = day

            self.dateLbl.config(text=day.date.replace('-', '/'))
            self.loadDebtLbl(day)
            self.hourList.forgetAll()

            slots = day.getSlots()
            for k in range(len(slots)):
                slot = slots[k]
                assert slot.hasDay()
                listItem = self.slotLoad(k, slot)

                if day.editable and self.lastActiveID == slot['ID']:
                    # print("MATCHES", listItem.frame)
                    self.activeSlot = listItem.frame
                    self.activeDay = day
                    self.activeSlot.setActive()
                    # listItem.frame.onPress()
                else:
                    listItem.frame.makeInactive()

            if self.activeSlot is not None:
                sameSlot = self.activeSlot.ID == self.lastActiveID
                sameDay = self.activeDay == day

                if sameSlot and sameDay:
                    self.activeSlot.setActive()
                else:
                    self.activeSlot.makeInactive()

            self.hourList.update()
            self.comments.delete('0.0', END)
            self.comments.insert(END, day.getReasons())
            self.validateComments()

        self.commentsUpdate(enable=day.editable)
        self.enableAddButton(enable=day.editable)

    def onSlotEdit(self, payload):
        self.setIsUpdating()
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
            print('CALLBACK', callback)
            callback(*args, **kwargs)

        # print("DEBT LOAD", self.currentDay.getDebtHours())
        self.setListUpdate()
        self.loadDebtLbl()
        self.unsetIsUpdating()

    def slotLoad(self, index, slot):
        listItem, isNew = self.hourList.makeOrAcquire(index)
        assert listItem.ID is not None
        # print("LISTITEM", listItem, isNew)

        if isNew or not hasattr(listItem, 'frame'):
            # print("EDITABEL", day.editable)
            slotFrame = HourLabel.HourLabel(
                listItem, selectable=slot.day.editable,
                slotInfo=slot, cmdWriter=self.onSlotEdit,
                infoBox=self, history=self.history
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
                slot, selectable=slot.day.editable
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
    LEFT_ARROW = '«'
    RIGHT_ARROW = '»'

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
            , text=self.LEFT_ARROW

            , onRelease=self.toggleHider
        )

        # self.parent.bind('<ButtonRelease-1>', self.toggleHider)
        self.toggleHider()
        self.grid(
            row=100, column=self.menu.acquireColumn(self)
            , sticky='se', padx=(0, 10)
        )

    def toggleHider(self, *args):
        if self.getText() == self.LEFT_ARROW:
            self.config(text=self.RIGHT_ARROW)
            self.onHide(False)
        else:
            self.config(text=self.LEFT_ARROW)
            self.onHide(True)

    def onHide(self, hide):
        if hide:
            self.origin.grid_remove()
            self.pyTracker.midline.grid_remove()
        else:
            self.origin.grid()
            self.pyTracker.midline.grid()
