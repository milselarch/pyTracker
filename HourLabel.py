from tkinter import *
import platform
import datetime
import random

import importlib
dk = importlib.__import__('dkinter')
render = importlib.__import__('renderer')


class HourLabel(dk.PlusFrame):
    labelIndex = 0

    def __init__(
        self, master, selectable=False, slotInfo=None,
        cmdWriter=None, *args, **kwargs
    ):
        dk.PlusFrame.__init__(self, master)
        __class__.labelIndex += 1
        master.hourLabel = self
        self.ID = __class__.labelIndex
        self.cmdWriter = cmdWriter
        self.master = master

        self.active = False
        self.hovering = False
        self.selectable = selectable
        self.slotInfo = slotInfo

        self.name = None
        self.wraplength = None
        self['bg'] = 'white'
        self.borderColor = 'grey42'
        self.strColor = '#00cc00'
        self.numColor = '#b300b3'
        self.boolColor = 'orange'
        self.font = ('Ubuntu', 14)
        self.arrowFont = ('Ubuntu', 12)
        self.statusColor = 'grey42'
        self.statusFont = ('Ubuntu', 14)
        self.wraplength = None
        self.onClick = lambda *arguments: None

        self.innerLeftPad = 8
        self.leftPad = 10
        self.rightPad = 8

        if platform.system() == "Linux":
            self.font = ('Anson', 14, 'bold')

        # ('comic neue',14,'bold') #('Verdana',14)
        self.bind('<Enter>', self.onEnter)
        self.bind('<Leave>', self.onLeave)
        self.make(*args, **kwargs)
        self.bind_tree(self, '<Button-1>', self.onPress)
        self.grid()

    def setWrapLength(self, wraplength):
        self.wraplength = wraplength
        self.nameLabel.config(wraplength=self.wraplength)

    def makeInactive(self):
        self.active = False
        self.disableSelect()
        self.editWrapper.grid_forget()

    def setActive(self):
        self.active = True
        self.bttnLine.config(bg=self.statusColor)
        self.entLine.config(bg=self.statusColor)

        self.nameEdit.delete('1.0', 'end')
        self.nameEdit.insert('1.0', self.slotInfo['name'])

        duration = float(self.slotInfo['duration']) * 3600
        # print("DURATION", duration)
        diff = datetime.timedelta(seconds=duration)

        hours = diff.seconds // 3600
        minutes = (diff.seconds // 60) % 60
        seconds = diff.seconds % 60
        strTime = f"{hours:02}:{minutes:02}:{seconds:02}"
        self.durationEntry.delete(0, 'end')
        self.durationEntry.insert(0, strTime)

        self.editWrapper.config(
            width=self.wraplength
        )
        self.editWrapper.grid(
            row=300, column=100, pady=(1, 0), sticky='ew'
        )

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

    def onPress(self, *args):
        # print('PRESS ARGS', args)
        if self.selectable and not self.active:
            self.setActive()
            self.onClick(self, self.slotInfo)

    def onEnter(self, *args):
        if self.selectable:
            self.hovering = True
            self.config(background=self.statusColor)
            self.editBox.config(bg=self.statusColor)
            self.bttnLine.config(bg=self.statusColor)
            self.entLine.config(bg=self.statusColor)

    def onLeave(self, *args):
        self.hovering = False
        if not self.active:
            print("DISABLE UI", random.random())
            self.disableSelect()
        else:
            self.disableEditUI()

        # self.commentWrapper.grid_forget()
        # print('LEAVE HOUR')

    def setOnPress(self, func):
        # print('PRESSCLICK', func)
        self.onClick = func

    def setStatus(self, text='X', fg='red', wraplength=None):
        self.statusColor = fg
        if self.hovering:
            self.config(background=self.statusColor)

        self.status.config(text=text, fg=fg)

    def moveUp(self, event, *args):
        index = self.master.getGridIndex()
        # widgetCount = self.master.getWigetCount()

        if index > 0:
            print("UPINDEX")
            self.master.moveUp(self)
            prevWidget = self.master.getWidgetByGridIndex(index - 1)
            prevOrdering = prevWidget.hourLabel.slotInfo['ordering']
            ordering = self.slotInfo['ordering']

            """
            self.cmdWriter({
                'cmd': cmd, 'filename': filename,
                'callback': self.loadGraph
            })
            print("ORDERS", ordering, prevOrdering)
            """

    def moveDown(self, event, *args):
        self.master.moveDown(self)

    def make(self, name='abc', data='meh', time=0, num=0):
        self.config(background='white')
        self.holdFrame = Frame(self, bg='white')
        self.holdFrame.grid(
            row=100, column=100, padx=2, pady=2
        )

        self.nameLabel = Label(
            self.holdFrame, text=name, anchor='w',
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
            justify='left', font=self.statusFont
        )
        self.status.grid(
            row=100, column=200, ipady=3, padx=(0, self.rightPad),
            sticky='ew'
        )

        self.editWrapper = Frame(self, bg='white')
        self.editBox = Frame(self.editWrapper, bg=self.statusColor)
        self.editWhite = Frame(self.editBox, bg='white')
        self.options = Frame(self.editWhite, bg='white')
        self.nameEdit = Text(
            self.editWhite, width=20, height=2, bd=2,
            background='white', relief='flat',
            font=self.font, fg='grey42', highlightcolor='white',
            selectbackground='grey32', selectborderwidth=0,
            highlightthickness=0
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

        self.entLine = Frame(self.editWhite, bg='pink', height=2)
        self.entLine.grid(row=150, column=100, sticky='ew')

        self.durationEntry = Entry(
            self.editWhite, background='white', relief='flat',
            font=self.font, fg='grey42', highlightcolor='white',
            selectbackground='grey32', width=10, highlightthickness=0
        )
        self.durationEntry.grid(
            padx=(self.innerLeftPad, 0), pady=2, row=200, column=100,
            sticky='ew'
        )

        self.bttnLine = Frame(self.editWhite, bg='pink', height=2)
        self.bttnLine.grid(row=250, column=100, sticky='ew')

        self.surplusBttn = dk.Button(
            self.options, font=self.font, fg='grey32',
            highlightcolor='white', bg='white',
            hoverFg='#1b9eea', pressFg='#417aeb',
            text="✛"  # , onRelease = self.onRefresh
        )
        self.surplusBttn.grid(row=100, column=200, sticky='w')

        self.upBttn = dk.Button(
            self.options, font=self.arrowFont, fg='grey32',
            highlightcolor='white', bg='white',
            hoverFg='#1b9eea', pressFg='#417aeb',
            text="▲", onRelease=self.moveUp
        )
        self.upBttn.grid(
            padx=(15, 0), pady=(0, 0), row=100, column=560,
            sticky='ns'
        )

        self.downBttn = dk.Button(
            self.options, font=self.arrowFont, fg='grey32',
            highlightcolor='white', bg='white',
            hoverFg='#ff9b5d', pressFg='#f44034',
            text="▼", onRelease=self.moveDown
        )
        self.downBttn.grid(
            padx=(0, 6), pady=(0, 0), row=100, column=570,
            sticky='ns'
        )

        self.midBuffer = Frame(self.options, bg='white', width=20)
        self.midBuffer.grid(sticky="nsew", row=100, column=250)

        self.deleteBttn = dk.Button(
            self.options, font=self.font, fg='grey32',
            highlightcolor='white', bg='white',
            hoverFg='#ff9b5d', pressFg='#f44034',
            text="Delete"  # , onRelease = self.onRefresh
        )
        self.deleteBttn.grid(padx=(0, 5), row=100, column=300)

        self.editBttn = dk.Button(
            self.options, font=self.font, fg='grey32',
            highlightcolor='white', bg='white',
            hoverFg='#1b9eea', pressFg='#417aeb',
            text="Edit"  # , onRelease = self.onRefresh
        )
        self.editBttn.grid(row=100, column=400)

        self.options.grid(
            padx=(self.innerLeftPad, self.rightPad), pady=2, row=300,
            column=100, sticky='ew'
        )

        self.editWhite.rowconfigure(200, weight=1)
        self.options.columnconfigure(250, weight=1)

        self.editBox.grid(row=100, column=100, sticky='ew')
        self.editWrapper.columnconfigure(100, weight=1)
        self.editBox.columnconfigure(100, weight=1)
        self.editWhite.columnconfigure(100, weight=1)
