from tkinter import *
from tkinter import ttk

from PIL import ImageTk
import platform

import importlib
dk = importlib.__import__('dkinter')
render = importlib.__import__('renderer')

class InfoBox(Frame):
    def __init__(self, master):
        Frame.__init__(self, master)
        self.activeSlot = None
        self.hideIcon = None

        self.hourListWidth = None
        self.hourListUpdated = False
        self.lockDay = None
        self.date = None
        self.lblWidth = None

        self.datefont = ("Ubuntu", 16)
        """
        if platform.system() == "Linux":
            self.datefont = ('Anson', 16, 'bold')
        """

        self.make()

        self['bg'] = 'white'
        self.grid(sticky='nsew', padx=25, pady=30)

    def loadIcons(self, master):
        if self.hideIcon == None:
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
            self.slotEditor.grid_forget()

    def make(self):
        self.header = Frame(self, bg='white')
        self.header.grid(row=0, column=100, sticky='w', padx=(10, 0))
        self.dateLbl = Label(
            self.header, text='27-7-2016', fg='grey42'
            , bg='white', font=self.datefont
            )
        self.dateLbl.grid(column=100,sticky='w')
        self.debtLbl = Label(
            self.header, text='0', fg='grey42'
            , bg='white', font=('Anson',12)
            )
        self.debtLbl.grid(row=0, column=200, sticky='w', padx=(10, 0))
        
        self.hourList = dk.WidgetList(self)
        self.slotEditor = SlotEditor(self)
        self.gridHourList(True)

        self.commentWrapper = Frame(self, bg='white')
        self.commentBox = Frame(self.commentWrapper, bg='grey82')
        self.commentWhite = Frame(self.commentBox, bg='white')
        self.comments = Text(
            self.commentWhite, width=20, height=3, bd=2
            ,background='white', relief='flat'
            ,font=('Ubuntu',14), fg='grey32', highlightcolor='white'
            ,selectbackground='grey32'
            )
        self.comments.grid(
            row=100,column=100,padx=3,pady=3,sticky='nsew'
            )
        #self.rowconfigure(100, weight=1)
        #self.commentBox.columnconfigure(100, weight=1)

        self.commentWhite.grid(
            padx=2,pady=2,row=100,column=100,sticky='nsew'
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

    def forcePopulate(self,*args,**kwargs):
        self.date = None
        self.populate(*args, **kwargs)
        self.update_idletasks()

    def onSlotPress(self, hourLabel, slotInfo):
        if self.activeSlot is not None:
            self.activeSlot.makeInactive()

        self.activeSlot = hourLabel
        print(slotInfo)

    def populate(self, day, lock=False):
        self.activeSlot = None
        self.gridHourList(show=True)
        self.imageCache = []
        
        if day == None:
            day = self.lockDay
        elif lock == True:
            self.lockDay = day

        #if self.lockDay == None and self.day
                
        if day.date != self.date:
            self.date = day.date
            self.dateLbl.config(text=day.date.replace('-', '/'))
            debtStr = str(round(day.debt, 2))

            if day.debt > 0:
                debtText = '+' + debtStr
                debtColor = '#f44034'
            elif day.debt < 0:
                debtText = debtStr
                debtColor = '#3d71ff'
            else:
                debtColor = "grey32"
                debtText = ''
                
            self.debtLbl.config(text=debtStr, fg=debtColor, anchor='n')
            self.hourList.wipe()

            slots = day.getSlots()
            for k in range(len(slots)):
                slot = slots[k]
                element = self.hourList.makeWidLbl()
                frame = HourLabel(
                    element, selectable=day.editable,
                    slotInfo=slot
                )

                frame.setOnPress(self.onSlotPress)
                
                if self.lblWidth == None:
                    #print("LBLASD")
                    frame.nameLabel.update_idletasks()
                    # self.lblWidth = frame.winfo_width()
                    self.lblWidth = frame.nameLabel.winfo_width()
                    #self.comments.config(width=self.lblWidth)

                if slot['surplus'] == 1:
                    if slot['name'] == 'socialised':
                        labelColor = '#ff9b5d'
                    elif day.isDentalSlot(slot):
                        labelColor = '#ff9b5d'
                    else:
                        labelColor = '#f44034'

                elif slot['surplus'] == -1:
                    labelColor = '#3d71ff'
                elif slot['name'] == 'walk':
                    labelColor = '#6db440'
                else:
                    if slot['duration'] == 1:
                        labelColor = 'white'
                    else:
                        labelColor = 'grey32'

                frame.setWrapLength(self.lblWidth)
                frame.nameLabel.config(text=day.getSlots()[k]['name'])
                frame.grid()

                if slot['duration'] > 1:
                    # "◙◎◉◍▢▣◫▥▤▦▧▨▩◧◨◩◪△▲"
                    # "◙◎◉◍▢▣◫▥▤▦▩◁◀▽▼▷▶△▲"
                    statusIcons = "◙◎◉◍▢▣◫▥▤▦▧▨▩◧◨◩◪▲▼"
                    status = statusIcons[int(slot['duration']) - 1]
                    frame.setStatus(text=status, fg=labelColor)
                elif slot['duration'] == 1:
                    frame.setStatus(text='●', fg=labelColor)
                elif slot['duration'] == 0.5:
                    frame.setStatus(text='◑', fg=labelColor)
                else:
                    secs = int(slot['duration']*3600)
                    #image = ImageTk.PhotoImage(render.makeImage(secs))
                    #print(image)

                    frame.status.seconds = secs
                    frame.status.labelColor = labelColor

                    #print(slot['duration'])

                    if 1 > slot['duration'] >= 0.5:
                        status = '◕'
                    elif 0.5 > slot['duration'] >= 0.25:
                        status = '◔'
                    elif 0.25 > slot['duration']:
                        status = '○'
                    else:
                        status = '_'
                        
                    frame.setStatus(text=status, fg=labelColor)
                    frame.status.bind('<Configure>', self.onResize)
                    #frame.image = image

                element.frame = frame

                if self.hourListWidth is None:
                    self.update_idletasks()

                width = self.winfo_width()
                if width > 1:
                    print('LABEL', width)
                    self.hourListWidth = width

            """
            if not self.hourListUpdated:
                # can't do this as hourList update 
                # will update scroll height too
                self.hourListUpdated = True
                self.hourList.update()
            """

            self.hourList.update()
            self.comments.delete('0.0', END)
            self.comments.insert(END, '\n'.join(day.reasons))

    def onResize(self, event):
        #print('E', event.width, event.height)
        #print(event.widget.seconds)
        secs = event.widget.seconds
        image = ImageTk.PhotoImage(render.makeVerticalImage(
            seconds=secs,
            width=event.width,
            height=event.height//3,
            fill=event.widget.labelColor
            ))

        #print(image.width(), image.height())

        event.widget.image = image
        event.widget.width = event.width
        event.widget.height = event.height - 6
        """
        event.widget.config(
            width=event.widget.width, height=event.widget.height
            ,image=image
            ,anchor='center'
            )
        """
        #event.widget['text'] = ''
        event.widget.bind('<Configure>', lambda *args: None)
        self.after(50, self.setImage, event.widget)

    def setImage(self, widget):
        #print(widget.seconds)
        if widget.winfo_exists():
            widget.config(
                width=widget.width, height=widget.height,
                image=widget.image,
                anchor='center'
                #,bg='black'
                )

class SlotEditor(dk.PlusFrame):
    def __init__(
        self, master, *args, **kwargs
    ):
        dk.PlusFrame.__init__(self, master)
        self.slotInfo = None
        self.make(*args, **kwargs)
        self.grid()

    def make(self):
        self.commentWrapper = Frame(self, bg='white')
        self.commentBox = Frame(self.commentWrapper, bg='grey82')
        self.commentWhite = Frame(self.commentBox, bg='white')
        self.comments = Text(
            self.commentWhite, width=20, height=3, bd=2
            , background='white', relief='flat'
            , font=('Ubuntu', 14), fg='grey32', highlightcolor='white'
            , selectbackground='grey32'
        )
        self.comments.grid(
            row=100, column=100, padx=3, pady=3, sticky='nsew'
        )
        # self.rowconfigure(100, weight=1)
        # self.commentBox.columnconfigure(100, weight=1)

        self.commentWhite.grid(
            padx=2, pady=2, row=100, column=100, sticky='nsew'
        )
        self.commentBox.grid(row=100, column=100, sticky='ew')
        self.commentWrapper.columnconfigure(100, weight=1)
        self.commentBox.columnconfigure(100, weight=1)
        self.commentWhite.columnconfigure(100, weight=1)
        self.commentWrapper.grid(
            row=300, column=100, pady=(14, 0), sticky='ew'
        )

    def set(self, slotInfo):
        self.slotInfo = slotInfo


class HourLabel(dk.PlusFrame):
    labelIndex = 0

    def __init__(
        self, master, selectable=False, slotInfo=None,
        *args, **kwargs
    ):
        dk.PlusFrame.__init__(self, master)
        __class__.labelIndex += 1
        self.ID = __class__.labelIndex

        self.hovering = False
        self.selectable = selectable
        self.slotInfo = slotInfo

        self.name = None
        self['bg'] = 'white'
        self.strColor = '#00cc00'
        self.numColor = '#b300b3'
        self.boolColor = 'orange'
        self.font = ('Ubuntu', 14)
        self.statusColor = 'grey42'
        self.statusFont = ('Ubuntu', 14)
        self.wraplength = None
        self.onClick = lambda *arguments: None

        if platform.system() == "Linux":
            self.font = ('Anson', 14, 'bold')

        #('comic neue',14,'bold') #('Verdana',14)
        self.bind('<Enter>', self.onEnter)
        self.bind('<Leave>', self.onLeave)
        self.make(*args, **kwargs)
        self.bind_tree(self, '<Button-1>', self.onPress)
        self.grid()

    def setWrapLength(self, wraplength):
        self.wraplength = wraplength

    def makeInactive(self):
        self.editWrapper.grid_forget()

    def bind_tree(self, widget, event, callback, add=''):
        "Binds an event to a widget and all its descendants."
        widget.bind(event, callback, add)
        for child in widget.children.values():
            self.bind_tree(child, event, callback)

    def onEnter(self, *args):
        if self.selectable:
            self.hovering = True
            self.config(background=self.statusColor)
            self.editBox.config(bg=self.statusColor)

    def onPress(self, *args):
        #print('PRESS ARGS', args)
        if self.selectable:
            self.onClick(self, self.slotInfo)

            self.editWrapper.config(
                width=self.wraplength
            )
            self.editWrapper.grid(
                row=300, column=100, pady=(1, 0), sticky='ew'
            )

    def onLeave(self, *args):
        self.hovering = False
        self.config(background='white')
        # self.commentWrapper.grid_forget()
        #print('LEAVE HOUR')

    def setOnPress(self, func):
        #print('PRESSCLICK', func)
        self.onClick = func

    def setStatus(self, text='X', fg='red'):
        self.statusColor = fg
        if self.hovering:
            self.config(background=self.statusColor)

        self.status.config(text=text, fg=fg)

    def make(self,name='abc', data='meh', time=0, num=0):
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
            row=100, column=100, ipady=3, padx=(10, 8)
            ,sticky='ew'
            )
        
        self.status = Label(
            self.holdFrame, anchor='w', bg='white',
            width=2, fg=self.statusColor, borderwidth=0,
            justify='left', font=self.statusFont
            )
        self.status.grid(
            row=100, column=200, ipady=3, padx=(0, 8),
            sticky='ew'
            )

        self.editWrapper = Frame(self, bg='white')
        self.editBox = Frame(self.editWrapper, bg=self.statusColor)
        self.editWhite = Frame(self.editBox, bg='white')
        self.nameEdit = Text(
            self.editWhite, width=20, height=3, bd=2
            , background='white', relief='flat'
            , font=self.font, fg='grey42', highlightcolor='white'
            , selectbackground='grey32'
        )
        self.nameEdit.grid(
            row=100, column=100, padx=3, pady=3, sticky='nsew'
        )
        # self.rowconfigure(100, weight=1)
        # self.commentBox.columnconfigure(100, weight=1)

        self.editWhite.grid(
            padx=2, pady=2, row=100, column=100, sticky='nsew'
        )
        self.editBox.grid(row=100, column=100, sticky='ew')
        self.editWrapper.columnconfigure(100, weight=1)
        self.editBox.columnconfigure(100, weight=1)
        self.editWhite.columnconfigure(100, weight=1)

        #self.addTag(self.nameLabel,self.tagName)
        """
        self.update_idletasks()

        self.width = self.nameLabel.winfo_width()
        self.nameLabel.config(
            wraplength=self.width
            )
        """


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
            , font=('Anson',16, 'bold'), fg='grey32'
            , highlightcolor='white', bg='white'
            , hoverFg='#1b9eea', pressFg='#417aeb'
            , text='⮞'

            , onRelease = self.toggleHider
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
