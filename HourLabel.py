from tkinter import *
from PIL import ImageTk
from PIL import _imagingtk
from TimeSlot import TimeSlot

import tkinter
import functools
import platform
import datetime
import mTypes
import random
import time
import re

import importlib
dk = importlib.__import__('dkinter')
render = importlib.__import__('renderer')
CmdTypes = importlib.__import__('CmdTypes')
Q_TYPES = CmdTypes.CmdTypes


class HourLabel(dk.PlusFrame):
    labelIndex = 0

    def __init__(
        self, master, cmdWriter, selectable,
        slotInfo, infoBox, history
    ):
        dk.PlusFrame.__init__(self, master)
        self.__class__.labelIndex += 1
        master.hourLabel = self
        self.ID = self.__class__.labelIndex

        self.history = history
        self.cmdWriter = cmdWriter
        self.infoBox = infoBox
        self.master = master

        self.onlySwapInfo = False

        self.active = False
        self.hovering = False
        self.selectable = selectable
        self.slotInfo = slotInfo

        self.name = None
        self.wraplength = None
        self['bg'] = 'white'
        self.borderColor = 'grey52'
        self.strColor = '#00cc00'
        self.numColor = '#b300b3'
        self.boolColor = 'orange'
        self.font = ('Ubuntu', 14)
        self.arrowFont = ('Ubuntu', 12)
        self.closeFont = ('Ubuntu', 13)
        self.statusColor = 'grey42'
        self.statusFont = ('Ubuntu', 14)
        self.wraplength = None
        self.onResize = lambda *args: None
        self.onClose = lambda *args: None
        self.onClick = lambda *args: None
        self.surplus = 0

        self.innerLeftPad = 8
        self.leftPad = 10
        self.rightPad = 8

        self.usesIconImage = None
        self.iconWidth = None
        self.iconHeight = None

        self.trace = None
        self.deferredEvent = None

        if platform.system() == "Linux":
            self.font = ('Anson', 14, 'bold')

        self.durationText = StringVar()
        self.lastDurationText = ""
        self.duration = self.slotInfo['duration'] * 3600

        # ('comic neue',14,'bold') #('Verdana',14)
        self.bind('<Enter>', self.onEnter)
        self.bind('<Leave>', self.onLeave)
        self.make()

        self.loadSlotInfo(slotInfo)
        self.bind_tree(self, '<Button-1>', self.onPress)
        self.grid()
        self.poll()

    @property
    def day(self):
        return self.slotInfo.day

    def maketrace(self):
        self.trace = mTypes.randstr(16)

    def poll(self):
        if self.infoBox.isBusy():
            pass
        elif self.deferredEvent is not None:
            self.deferredEvent.callOnMatch(self.slotInfo, self.trace)
            self.deferredEvent = None
            self.enableButtons()

        return self.after(250, self.poll)

    def iconPoll(self):
        if self.iconWidth is not None:
            return

        iconWidth = self.status.winfo_width()

        if iconWidth > 0:
            self.iconWidth = iconWidth
            self.iconHeight = self.status.winfo_height()
            return

        return self.after(100, self.iconPoll)

    def setWrapLength(self, wraplength):
        self.wraplength = wraplength
        self.nameLabel.config(wraplength=self.wraplength)

    def makeInactive(self):
        self.active = False
        self.disableSelect()
        self.editWrapper.grid_forget()

    def setActive(self):
        self.active = True
        if self.hovering:
            self.config(bg=self.statusColor)
            self.bttnLine.config(bg=self.statusColor)
            self.entLine.config(bg=self.statusColor)
        else:
            self.onLeave()

        # self.setNameEdit(self.name)
        # self.setDurationEntry(self.duration)

        print(f'WRAP LENGTH {self.wraplength}')
        self.editWrapper.config(width=self.wraplength)
        self.editWrapper.grid(
            row=300, column=100, pady=(1, 0),
            sticky='ew'
        )

        # https://www.kite.com/python/docs/tkinter.Frame.grid_propagate
        # self.editWrapper.grid_propagate(False)

        self.update_idletasks()
        width = self.winfo_width()
        print('WIDTH', width)

    def setNameLabel(self, name=None):
        if name is None:
            name = self.name

        self.nameLabel.config(text=name)

    def setNameEdit(self, name=None):
        if name is None:
            name = self.name

        self.nameEdit.delete('1.0', 'end')
        self.nameEdit.insert('1.0', name)

    def setDurationEntry(self, duration=None):
        if duration is None:
            duration = self.duration

        # print("DURATION", duration)
        diff = datetime.timedelta(seconds=duration)
        hours = diff.seconds // 3600
        minutes = (diff.seconds // 60) % 60
        seconds = diff.seconds % 60
        strTime = f"{hours:02}:{minutes:02}:{seconds:02}"
        # print("STRTIME", strTime, duration)
        self.lastDurationText = strTime
        self.durationText.set(strTime)

    def disableSelect(self):
        if self.active:
            self.config(background=self.borderColor)
            self.bttnLine.config(bg=self.borderColor)
            self.entLine.config(bg=self.borderColor)
        else:
            self.config(background="white")

    def disableEditUI(self):
        self.config(background=self.borderColor)
        self.editBox.config(bg=self.borderColor)
        self.bttnLine.config(bg=self.borderColor)
        self.entLine.config(bg=self.borderColor)

    def bind_tree(self, widget, event, callback, add=''):
        "Binds an event to a widget and all its descendants."
        widget.bind(event, callback, add)
        for child in widget.children.values():
            self.bind_tree(child, event, callback)

    def disableButtons(self):
        self.upBttn.config(disabled=True)
        self.downBttn.config(disabled=True)
        self.deleteBttn.config(disabled=True)
        self.editBttn.config(disabled=True)

    def enableButtons(self):
        self.upBttn.config(disabled=False)
        self.downBttn.config(disabled=False)
        self.deleteBttn.config(disabled=False)
        self.editBttn.config(disabled=False)

    def loadHoverUI(self):
        if self.hovering:
            self.config(background=self.statusColor)
            self.editBox.config(bg=self.statusColor)
            self.bttnLine.config(bg=self.statusColor)
            self.entLine.config(bg=self.statusColor)

    def onPress(self, *args):
        # print('PRESS ARGS', args)
        if self.selectable and not self.active:
            # print("SETTING")
            self.setActive()
            self.onClick(self, self.slotInfo)

    def onEnter(self, *args):
        if self.selectable:
            self.hovering = True
            self.loadHoverUI()

    def onLeave(self, *args):
        self.hovering = False
        if not self.active:
            # print("DISABLE UI", random.random())
            self.disableSelect()
        else:
            self.disableEditUI()

        # self.commentWrapper.grid_forget()
        # print('LEAVE HOUR')

    def setOnPress(self, func):
        # print('PRESSCLICK', func)
        self.onClick = func

    def setOnClose(self, func):
        self.onClose = func

    def setOnResize(self, func):
        self.onResize = func

    def collapse(self, *args):
        self.makeInactive()
        self.onClose(self)
        self.onResize()

    def swapInfoByIndex(
        self, targetIndex, jump=False, reverse=False,
        press=True
    ):
        widgetCount = self.getWidgetCount()
        assert widgetCount >= targetIndex >= 0
        targetWidget = self.getWidgetByIndex(targetIndex)
        targetLabel = targetWidget.hourLabel

        pressLbl1 = not jump
        lbl1, lbl2 = targetLabel, self
        if reverse:
            lbl2, lbl1 = lbl1, lbl2

        self.swapInfo(
            lbl1, lbl2, pressLbl1=pressLbl1, press=press
        )

    def swapInfo(
        self, label1, label2, pressLbl1=True, press=True
    ):
        self.infoBox.setIsUpdating()
        info1, info2 = label1.slotInfo, label2.slotInfo
        # print('INFO1', info1)
        # print('INFO2', info2)
        TimeSlot.swapInfo(info1, info2)
        # print('POST-INFO1', info1)
        # print('POST-INFO2', info2)

        label1.reload()
        label2.reload()

        if not press:
            pass
        elif pressLbl1:
            label1.onPress()
        else:
            label2.onPress()

        self.cmdWriter({
            'callback': self.infoBox.onHourEditDone,
            'cmd': Q_TYPES.SWAP_SLOTS,
            'slot1': info1.copy(),
            'slot2': info2.copy()
        })

    def getWidgetByIndex(self, index=None, showForgotten=False):
        if index is None:
            index = self.getGridIndex(
                showForgotten=showForgotten
            )
        return self.master.getWidgetByGridIndex(
            index, showForgotten=showForgotten
        )

    def getSlotByIndex(self, index):
        widget = self.getWidgetByIndex(index, showForgotten=False)
        return widget.hourLabel.slotInfo

    def getOrderingByIndex(self, index):
        return self.getSlotByIndex(index).ordering

    def getGridIndex(self, showForgotten=False):
        return self.master.getGridIndex(
            showForgotten=showForgotten
        )

    def getWidgetCount(self, showForgotten=False):
        return self.master.getWigetCount(
            showForgotten=showForgotten
        )

    @property
    def days(self):
        return self.history.days

    def tryMoveOrderUp(self):
        index = self.getGridIndex()
        assert index > 0
        prevOrdering = self.getOrderingByIndex(index - 1)
        prevPrevOrdering = prevOrdering - 9973

        if index >= 2:
            prevPrevOrdering = self.getOrderingByIndex(index - 2)
        elif self.days.hasOrdering(prevPrevOrdering):
            return False

        newOrdering = int((prevPrevOrdering + prevOrdering) / 2)
        assert prevOrdering >= prevPrevOrdering
        if not (prevOrdering > newOrdering > prevPrevOrdering):
            return False

        self.slotInfo.setOrdering(newOrdering, trigger=False)
        assert newOrdering > prevPrevOrdering
        self.master.moveUp(self)
        if self.day is not None:
            self.day.reorder(trigger=False)

        if self.slotInfo.saved:
            self.infoBox.setIsUpdating()
            self.cmdWriter({
                'callback': self.infoBox.onHourEditDone,
                'slot': self.slotInfo,
                'cmd': Q_TYPES.EDIT_SLOT
            })

        return True

    def moveUp(self, event, *args):
        if self.infoBox.isBusy():
            return

        if not self.slotInfo.saved:
            self.master.moveUp()
            return

        index = self.getGridIndex()
        if index == 0:
            return
        elif not self.getSlotByIndex(index - 1).saved:
            print('IGNORE UP UNSAVED')
            self.master.moveUp()
            return

        successful = False
        if not self.onlySwapInfo:
            successful = self.tryMoveOrderUp()

        if not successful:
            print('SWAP-WITH-INFO')
            self.swapInfoByIndex(index - 1)
        else:
            print('SWAP-WITH-ORDER')

    def tryMoveOrderDown(self):
        index = self.getGridIndex()
        assert index < self.getWidgetCount() - 1
        nextOrdering = self.getOrderingByIndex(index + 1)
        nextNextOrdering = nextOrdering + 9973

        if index < self.getWidgetCount() - 2:
            nextNextOrdering = self.getOrderingByIndex(index + 2)
        elif self.days.hasOrdering(nextNextOrdering):
            return False

        assert nextNextOrdering >= nextOrdering
        newOrdering = int((nextNextOrdering + nextOrdering) / 2)
        if not (nextNextOrdering > newOrdering > nextOrdering):
            return False

        self.slotInfo.setOrdering(newOrdering, trigger=False)
        assert newOrdering > nextOrdering
        self.master.moveDown(self)
        if self.day is not None:
            self.day.reorder(trigger=False)

        if self.slotInfo.saved:
            self.infoBox.setIsUpdating()
            self.cmdWriter({
                'callback': self.infoBox.onHourEditDone,
                'slot': self.slotInfo,
                'cmd': Q_TYPES.EDIT_SLOT
            })

        return True

    def moveDown(self, event, *args):
        if self.infoBox.isBusy():
            return

        if not self.slotInfo.saved:
            self.master.moveDown()
            return

        index = self.getGridIndex()
        if index == self.getWidgetCount() - 1:
            return
        elif not self.getSlotByIndex(index + 1).saved:
            print('IGNORE DOWN UNSAVED')
            self.master.moveDown()
            return

        successful = False
        if not self.onlySwapInfo:
            successful = self.tryMoveOrderDown()

        if not successful:
            print('SWAP-WITH-INFO')
            self.swapInfoByIndex(index + 1)
        else:
            print('SWAP-WITH-ORDER')

    def setStatusText(self, text='X', fg='red'):
        self.statusColor = fg
        if self.hovering:
            self.config(background=self.statusColor)

        self.status.labelColor = fg
        self.status.config(text=text, fg=fg, justify='center')

    def statusLoad(self, name, seconds, surplus, isDental):
        statusRender = False
        hours = seconds / 3600

        if surplus == 1:
            if name == 'socialised':
                labelColor = '#ff9b5d'
            elif isDental:
                # self.dayRef.isDentalSlot(slot)
                labelColor = '#ff9b5d'
            else:
                labelColor = '#f44034'

        elif surplus == -1:
            labelColor = '#3d71ff'
        elif name == 'walk':
            labelColor = '#6db440'
        else:
            if hours == 1:
                labelColor = '#333333'
            else:
                labelColor = '#525252' #'grey32'

        #frame.setWrapLength(self.lblWidth)
        #frame.nameLabel.config(text=day.getSlots()[k]['name'])
        #frame.grid()

        if seconds in (3600, 3601):
            status = '●'
        elif 1.25 > hours >= 1:
            status = '◷'
        elif 1.5 > hours >= 1.25:
            status = '◶'
        elif 1.75 > hours >= 1.5:
            status = '◵'
        elif 2 > hours >= 1.75:
            status = '◴'

        elif hours > 1:
            # "◙◎◉◍▢▣◫▥▤▦▧▨▩◧◨◩◪△▲"
            # "◙◎◉◍▢▣◫▥▤▦▩◁◀▽▼▷▶△▲"
            # "◵◎◉◍▢▣◫▥▤▦▧▨▩◧◨◩◪▣◆◼"
            statusIcons = "◎◉◍▢▣◫▥▤▦▧▨▩◧◨◩◪▣◆◼"
            # print("HOURS", hours)
            status = statusIcons[int(hours) - 2]
        elif hours == 0.5:
            status = '◑'
        else:
            assert seconds < 3600
            statusRender = True
            secs = int(hours * 3600)
            # image = ImageTk.PhotoImage(render.makeImage(secs))
            # print(image)

            self.status.seconds = secs
            self.status.labelColor = labelColor

            # print(slot['duration'])

            if 1 > hours >= 0.5:
                status = '◕'
            elif 0.5 > hours >= 0.25:
                status = '◔'
            elif 0.25 > hours:
                status = '○'
            else:
                status = '_'

        self.setStatusText(text=status, fg=labelColor)

        if statusRender is True:
            # print("STATUS RENDER", self.iconWidth)
            if self.usesIconImage is False:
                self.status.grid_forget()
                self.statusIcon.grid(
                    row=100, column=200, ipady=3,
                    padx=(0, self.rightPad),
                    sticky='ew'
                )

                self.status.update_idletasks()
                self.iconWidth = self.status.winfo_width()
                self.iconHeight = self.status.winfo_height()

            self.usesIconImage = True

            if self.iconWidth is None:
                self.statusIcon.bind('<Configure>', self.onResizeStatus)
                self.iconPoll()
            else:
                # print("RENDER IAMGE")
                self.renderImage(
                    self.duration, self.iconWidth,
                    self.iconHeight // 3,
                    labelColor
                )

                self.setImage()
        else:
            # print("CLEAR IMAGE")
            # self.status.image.blank()

            #self.setStatusText(text=status, fg=labelColor)
            if self.usesIconImage:
                self.statusIcon.grid_forget()
                self.status.grid(
                    row=100, column=200, ipady=3, padx=(0, self.rightPad),
                    sticky='ew'
                )

            self.statusIcon.bind('<Configure>', lambda *args: None)
            self.usesIconImage = False

    def onResizeStatus(self, event):
        # print("SET ICON WIDTH", event.width)
        self.iconWidth = event.width
        self.iconHeight = event.height
        self.renderImage(
            self.duration, event.width, event.height // 3,
            event.widget.labelColor
        )

        """
        event.widget.config(
            width=event.widget.width, height=event.widget.height
            ,image=image
            ,anchor='center'
            )
        """
        event.widget.bind('<Configure>', lambda *args: None)
        self.after(50, self.setImage, event.widget)

    def renderImage(self, secs, width, height, color):
        image = ImageTk.PhotoImage(render.makeVerticalImage(
            seconds=secs, width=width, height=height, fill=color
        ))

        self.statusIcon.image = image
        self.statusIcon.width = width
        self.statusIcon.height = height

        """
        # print(image.width(), image.height())
        event.widget.image = image
        event.widget.width = event.width
        event.widget.height = event.height - 6
        """

    def setImage(self, widget=None):
        if widget is None:
            widget = self.statusIcon

        #print(widget.seconds)
        if widget.winfo_exists():
            widget.config(
                width=widget.width, height=widget.height,
                image=widget.image,
                anchor='center'
                # ,bg='black'
            )

    def loadSlotInfo(self, slotInfo, selectable=None):
        if selectable is not None:
            self.selectable = selectable

        self.slotInfo = slotInfo
        self.reload(day=self.day, stackReset=True)

    def reload(self, day=None, stackReset=True):
        if day is None:
            day = self.day

        ID = None
        if self.slotInfo.ID is not None:
            ID = self.slotInfo['ID']

        duration = int(self.slotInfo.duration)

        self.load(
            ID=ID, name=self.slotInfo.name,
            duration=duration,
            surplus=self.slotInfo.surplus,
            isDental=self.slotInfo.isDental(),
            day=day
        )

        if stackReset:
            # reset undo / redo stack
            self.nameEdit.edit_reset()

    def load(
        self, ID, name, duration, surplus,
        isDental=False, day=None
    ):
        self.slotID = ID
        self.name = name
        self.duration = duration
        self.surplus = surplus
        assert self.surplus in (-1, 0, 1)

        self.setNameLabel(name=self.name)
        self.setNameEdit(name=self.name)
        self.setDurationEntry(duration=self.duration)
        self.setSurplus(surplus=self.surplus)
        self.statusLoad(
            name=name, seconds=duration, surplus=surplus,
            isDental=isDental
        )

        self.loadHoverUI()

    def make(self):
        self.config(background='white')
        self.holdFrame = Frame(self, bg='white')
        self.holdFrame.grid(
            row=100, column=100, padx=2, pady=2
        )

        self.nameLabel = Label(
            self.holdFrame, anchor='w',
            bg='white', width=20, fg='grey42',
            justify='left', font=self.font
        )
        self.nameLabel.grid(
            row=100, column=100, ipady=3, padx=(self.leftPad, 0)
            , sticky='ew'
        )

        self.status = Label(
            self.holdFrame, anchor='w', bg='white',
            width=2, fg=self.statusColor, borderwidth=0,
            justify='center', font=self.statusFont
        )
        self.status.grid(
            row=100, column=200, ipady=3, padx=(0, self.rightPad),
            sticky='ew'
        )

        self.statusIcon = Label(
            self.holdFrame, anchor='w', bg='white',
            width=2, fg=self.statusColor, borderwidth=0,
            justify='center', font=self.statusFont
        )
        """
        self.statusIcon.grid(
            row=100, column=200, ipady=3, padx=(0, self.rightPad),
            sticky='ew'
        )
        """

        self.editWrapper = Frame(self, bg='white')
        self.editBox = Frame(self.editWrapper, bg=self.statusColor)
        self.editWhite = Frame(self.editBox, bg='white')
        self.options = Frame(self.editWhite, bg='white')
        self.nameEdit = dk.Text(
            self.editWhite, width=20, height=2, bd=2,
            background='white', relief='flat',
            font=self.font, fg='grey42', highlightcolor='white',
            selectbackground='grey32', selectborderwidth=0,
            highlightthickness=0, undo=True,
            autoseparators=True
        )

        self.nameEdit.grid(
            row=100, column=100, padx=(self.innerLeftPad, self.rightPad),
            pady=3, sticky='nsew'
        )
        # self.rowconfigure(100, weight=1)
        # self.commentBox.columnconfigure(100, weight=1)

        self.editWhite.grid(
            padx=2, pady=2, row=100, column=100,
            sticky='nsew'
        )

        self.entLine = Frame(self.editWhite, bg='white', height=2)
        self.entLine.grid(row=150, column=100, sticky='ew')

        #self.validator = self.register(self.validateDuration)
        self.durationEntry = Entry(
            self.editWhite, background='white', relief='flat',
            font=self.font, fg='grey42', highlightcolor='white',
            selectbackground='grey32', width=10, highlightthickness=0,
            #validatecommand=(self.validator, "%P"),
            textvariable=self.durationText,
            validate="key"
        )
        self.durationText.trace('w', self.validateDuration)
        self.durationEntry.grid(
            padx=(self.innerLeftPad, 0), pady=2, row=200, column=100,
            sticky='ew'
        )

        self.bttnLine = Frame(self.editWhite, bg='white', height=2)
        self.bttnLine.grid(row=250, column=100, sticky='ew')

        self.surplusBttn = dk.Button(
            self.options, font=self.font, fg='grey32',
            highlightcolor='white', bg='white',
            hoverFg='#1b9eea', pressFg='#417aeb',
            text="✛", onRelease=self.onSurplusToggle,
            width=2, anchor='sw'
        )
        self.surplusBttn.grid(
            row=100, column=200, sticky='sw', padx=(0, 8)
        )

        self.upBttn = dk.Button(
            self.options, font=self.arrowFont, fg='grey32',
            highlightcolor='white', bg='white', anchor='n',
            hoverFg='#1b9eea', pressFg='#417aeb',
            text="▲", onRelease=self.moveUp
        )
        self.upBttn.grid(
            padx=(10, 0), pady=(0, 0), row=100, column=560,
            sticky='ns'
        )

        self.downBttn = dk.Button(
            self.options, font=self.arrowFont, fg='grey32',
            highlightcolor='white', bg='white', anchor='n',
            hoverFg='#ff9b5d', pressFg='#f44034',
            text="▼", onRelease=self.moveDown
        )
        self.downBttn.grid(
            padx=(0, 6), pady=(0, 0), row=100, column=570,
            sticky='ns'
        )

        self.closeBttn = dk.Button(
            self.options, font=self.closeFont, fg='grey32',
            highlightcolor='white', bg='white',
            hoverFg='#ff9b5d', pressFg='#f44034', justify='center',
            text="✖", onRelease=self.collapse
        )
        self.closeBttn.grid(
            padx=(0, 6), pady=(1, 1), row=100, column=600,
            sticky='s'
        )

        self.midBuffer = Frame(self.options, bg='white', width=20)
        self.midBuffer.grid(sticky="nsew", row=100, column=580)

        self.deleteBttn = dk.Button(
            self.options, font=self.font, fg='grey32',
            highlightcolor='white', bg='white',
            hoverFg='#ff9b5d', pressFg='#f44034',
            text="Delete", onRelease=self.onDelete
        )
        self.deleteBttn.grid(
            padx=(0, 5), row=100, column=300,
            sticky='ws'
        )

        self.editBttn = dk.Button(
            self.options, font=self.font, fg='grey32',
            highlightcolor='white', bg='white',
            hoverFg='#1b9eea', pressFg='#417aeb',
            text="Edit", onRelease=self.onEdit
        )
        self.editBttn.grid(
            row=100, column=400, sticky='ws'
        )

        self.options.grid(
            padx=(self.innerLeftPad, self.rightPad), pady=2, row=300,
            column=100, sticky='ew'
        )

        self.editWhite.rowconfigure(200, weight=1)
        self.options.columnconfigure(580, weight=1)

        self.editBox.grid(row=100, column=100, sticky='ew')
        self.editWrapper.columnconfigure(100, weight=1)
        self.editBox.columnconfigure(100, weight=1)
        self.editWhite.columnconfigure(100, weight=1)

    def deferIf(self, func):
        def callback(*args, **kwargs):
            callable = lambda *_: func(*args, **kwargs)

            if self.infoBox.isBusy():
                self.makeTrace()
                print('TRACE', self.trace)
                self.deferredEvent = DeferredEvent(
                    callable, self.slotInfo.stamp,
                    self.trace
                )
            else:
                func(*args, **kwargs)

        return callback

    def redoEditName(self, event):
        try:
            self.nameEdit.edit_redo()
        except tkinter.TclError as e:
            pass

        return "break"

    def selectEditName(self, event):
        self.nameEdit.tag_add("sel", "1.0", "end")
        return "break"

    def pastIntoEditName(self, event):
        clipboard_text = ""
        start = self.nameEdit.index('insert')

        try:
            clipboard_text = self.clipboard_get()
        except tkinter.TclError:
            pass

        try:
            # try to replace selection with clipboard
            end = self.nameEdit.index("sel.last")
            start = self.nameEdit.index("sel.first")
            self.nameEdit.replace(start, end, clipboard_text)
        except tkinter.TclError:
            # otherwise just insert clipboard text into nameEdit
            self.nameEdit.insert(start, clipboard_text)
            self.nameEdit.edit_modified(False)

        return "break"

    def onDelete(self, *args, force=False):
        if not force and self.infoBox.isBusy():
            return

        self.master.forget()
        self.slotInfo.delete()
        self.infoBox.setInactive()

        if self.slotID is not None:
            self.cmdWriter({
                'callback': self.infoBox.onHourEditDone,
                'cmd': Q_TYPES.DELETE_SLOT,
                'slot': self.slotInfo
            })
        else:
            print('BLANK-SLOT-DELETE', self.slotInfo)

    def saveAndSwapInfo(self):
        index = self.getGridIndex()
        self.swapInfoByIndex(index + 1, jump=False)
        self.slotInfo.save()

        if self.day is not None:
            self.day.reorder(trigger=False)

        self.infoBox.refresh()
        # self.update_idletasks()

    def isLastSlot(self):
        index = self.getGridIndex()
        lastIndex = self.getWidgetCount() - 1
        return index == lastIndex

    def onEdit(self, *args):
        if self.infoBox.isBusy():
            return

        rawName = self.nameEdit.get('1.0', 'end')
        self.name = rawName.replace('\n', ' ').strip()
        self.load(
            isDental=self.slotInfo.isDental(self.name),
            duration=self.duration, surplus=self.surplus,
            name=self.name, ID=self.slotID
        )

        savables = [
            not self.slotInfo.saved,
            self.slotInfo.setName(self.name),
            self.slotInfo.setDuration(self.duration),
            self.slotInfo.setSurplus(self.surplus)
        ]

        savable = functools.reduce(
            lambda a, b: a or b, savables
        )

        if not savable:
            print('NOT SAVALBE', savables, self.slotInfo)
            return

        cmd = Q_TYPES.EDIT_SLOT
        if not self.slotInfo.saved:
            assert self.slotInfo.ID is None
            cmd = Q_TYPES.SAVE_SLOT
            lastIndex = self.getWidgetCount() - 1
            index = self.getGridIndex()

            if index != lastIndex:
                nextOrdering = self.getOrderingByIndex(index + 1)

                if index > 0:
                    prevOrdering = self.getOrderingByIndex(index - 1)
                else:
                    prevOrdering = nextOrdering - 9973

                assert nextOrdering > prevOrdering
                hasGap = nextOrdering - prevOrdering > 1
                newOrdering = int((prevOrdering + nextOrdering) / 2)
                isNew = not self.days.hasOrdering(newOrdering)

                if not self.onlySwapInfo and isNew and hasGap:
                    self.slotInfo.setOrdering(newOrdering)
                    self.day.reorder(trigger=False)
                    self.setActive()
                else:
                    print("SAVESWAPINOF")
                    self.saveAndSwapInfo()
                    return

            assert self.slotInfo.ID is None
            self.slotInfo.save()

        # print('SLOTEDIT', self.slotInfo)
        return self.cmdWriter({
            'callback': self.onEditDone,
            'slot': self.slotInfo,
            'cmd': cmd
        })

    def getOrderingBefore(self, ordering):
        return self.days.getOrderingBefore(ordering)

    def getOrderingAfter(self, ordering):
        return self.days.getOrderingAfter(ordering)

    def onEditDone(self, response):
        assert self.slotInfo.ID is not None
        # print(f'LABELS {self.infoBox.activeSlot} {self.master}')
        # self.infoBox.setLastActiveID(self.master.ID)

    def onSurplusToggle(self, *args):
        allowedValues = (-1, 0, 1)
        assert self.surplus in allowedValues
        newSurplus = allowedValues[
            (allowedValues.index(self.surplus) + 1) %
            len(allowedValues)
        ]

        self.setSurplus(newSurplus)

    def setSurplus(self, surplus):
        assert surplus in (-1, 0, 1)
        self.surplus = surplus

        if surplus == 1:
            self.surplusBttn.config(
                hoverFg='#1b9eea', pressFg='#417aeb', text='✛'
            )
        elif surplus == 0:
            self.surplusBttn.config(
                hoverFg='grey42', pressFg='grey52', text='⬛'
            )
        else:
            self.surplusBttn.config(
                hoverFg='#ff9b5d', pressFg='#f44034', text='—'
            )

    def validateDuration(self, nm, idx, mode):
        entryInput = self.durationText.get()
        matches = re.match(
            "^([0-9]{0,2}):([0-9]{0,2}):([0-9]{0,2})$",
            entryInput
        )

        valid = True
        if matches is None:
            valid = False
        else:
            groups = matches.groups()
            hours, minutes, seconds = [
                0 if group == '' else int(group)
                for group in groups
            ]

            #print("GROUS", groups)
            if (minutes >= 60) or (seconds >= 60):
                valid = False

            duration = hours * 3600 + minutes * 60 + seconds
            self.duration = duration
            if duration >= 20 * 3600 or duration == 0:
                valid = False

        if not valid:
            self.durationText.set(self.lastDurationText)
        else:
            self.lastDurationText = entryInput


class DeferredEvent(object):
    def __init__(self, func, stamp, identifier):
        self.stamp = stamp
        self.identifier = identifier
        self.func = func

    def matches(self, slot, trace):
        return (
            self.stamp == slot.stamp and
            self.identifier == trace
        )

    def callOnMatch(self, slot, trace):
        if self.matches(slot, trace):
            self.func()
