from tkinter import *
from tkinter import ttk
from collections import deque

import tkinter
import platform
import copy
import time

"""
ability to append callback before colour change?
"""
print('DKINTER 2-05')


class Entry(tkinter.Entry):
    STACK_MAX_LENGTH = 100
    _ID = 0

    def __init__(
        self, master, *args, textvariable=None,
        undo=True, **kwargs
    ):
        super().__init__(
            master, *args, textvariable=textvariable, **kwargs
        )

        type(self)._ID += 1
        self.ID = type(self)._ID

        self.bind('<Control-x>', self.cut)
        self.bind('<Control-z>', self.undo)
        self.bind('<Control-y>', self.redo)
        self.bind('<Control-a>', self.selectAll)
        self.bind('<Control-v>', self.paste)

        self.steps = -1
        self.undo = undo
        self.changes = deque([])

        if textvariable is not None:
            self.var = textvariable
            # print(f'VAR-SEETT {[self.var.get()]}')
        else:
            self.var = StringVar()
            # print('VAR-NONNE')

        self.addChanges()

    def getVar(self):
        return self.var

    def selectAll(self, *args):
        self.select_range(0, 'end')
        return "break"

    def cut(self, event):
        if self.hasChanged():
            self.addChanges()

        try:
            # try to replace selection with clipboard
            end = self.index("sel.last")
            start = self.index("sel.first")
            selection = self.get()[start:end]

            self.clipboard_clear()
            self.clipboard_append(selection)
            self.delete(start, end)

        except tkinter.TclError:
            pass

        self.addChanges()
        return "break"

    def paste(self, *args):
        if self.hasChanged():
            self.addChanges()

        clipboard_text = ""
        start = self.index('insert')

        try:
            clipboard_text = self.clipboard_get()
        except tkinter.TclError:
            pass

        try:
            # try to replace selection with clipboard
            end = self.index("sel.last")
            start = self.index("sel.first")
            self.delete(start, end)
            self.insert(start, clipboard_text)
        except tkinter.TclError:
            # otherwise just insert clipboard text into nameEdit
            self.insert(start, clipboard_text)

        self.addChanges()
        return "break"

    def hasChanged(self):
        empty = len(self.changes) == 0
        return empty or (
            (self.get() != self.changes[-1]) and
            (self.steps == len(self.changes) - 1)
        )

    def undo(self, event=None):
        # print('ECENZ', time.time(), self.steps, self.changes)
        if self.hasChanged():
            # print('H-CHANGED')
            self.var.set(self.changes[self.steps])

        elif self.steps > 0:
            # print('STEPS', self.steps)
            self.steps -= 1
            self.var.set(self.changes[self.steps])

        return "break"

    def redo(self, event=None):
        if self.steps < len(self.changes):
            self.var.set(self.changes[self.steps])
            self.steps += 1

        return "break"

    def addChanges(self, event=None, check=True):
        if not check or self.hasChanged():
            self.changes.append(self.var.get())

            if len(self.changes) > self.STACK_MAX_LENGTH:
                self.changes.popleft()
            else:
                self.steps += 1

    def stackReset(self):
        self.steps = 0
        self.changes.clear()
        self.changes.append(self.var.get())


class Text(tkinter.Text):
    def __init__(
        self, master, *args, undo=True,
        autoseparators=True, **kwargs
    ):
        super().__init__(
            master, *args, autoseparators=autoseparators,
            undo=undo, **kwargs
        )

        self.bind('<Control-z>', self.undoEdit)
        self.bind('<Control-y>', self.redoEdit)
        self.bind('<Control-a>', self.selectAll)
        self.bind('<Control-v>', self.paste)

    def undoEdit(self, *args):
        try:
            self.edit_undo()
        except tkinter.TclError as e:
            pass

        return "break"

    def redoEdit(self, *args):
        try:
            self.edit_redo()
        except tkinter.TclError as e:
            pass

        return "break"

    def selectAll(self, *args):
        self.tag_add("sel", "1.0", "end")
        return "break"

    def paste(self, *args):
        clipboard_text = ""
        start = self.index('insert')

        try:
            clipboard_text = self.clipboard_get()
        except tkinter.TclError:
            pass

        try:
            # try to replace selection with clipboard
            end = self.index("sel.last")
            start = self.index("sel.first")
            self.replace(start, end, clipboard_text)
        except tkinter.TclError:
            # otherwise just insert clipboard text into nameEdit
            self.insert(start, clipboard_text)
            self.edit_modified(False)

        return "break"


class Button(Frame):
    ID = 0
    tagNames = []
    
    def __init__(self,master, **kwargs):
        Frame.__init__(self, master)
        self.Frame = Frame

        self.holder = Frame(
            self,bd=0,highlightthickness=0
            )
        self.holder.grid(row=100,column=100,sticky='nsew')
        self.holder.rowconfigure(100,weight=1)
        self.holder.columnconfigure(100,weight=1)
        
        self.dkType = 'dk.Bttn'
        self.tagName = "%s:%s" % (self.dkType, str(self.ID))

        while self.tagName in self.tagNames:
            type(self).ID += 1
            self.tagName = "%s:%s" % (self.dkType, str(self.ID))

        self.tagNames.append(self.tagName)

        self.fg = 'black'
        
        self.default = {
            'text':None
            ,'bg':None #'white'
            ,'fg':None #'grey22'
            ,'hoverBg':None
            ,'hoverFg':None
            ,'pressBg':None
            ,'pressFg':None
            #,'font':('calibri',13,'normal')
            ,'highlightthickness': 0
            ,'highlightbackground': None
            }
        """
        for item in kwargs:
            if item not in default:
                raise IndexError(item)
        """

        self.border = 0
        self.borderColor = None
        #self.passive = False

        self.pressed = False
        self.hovered = False

        self.onPress = lambda x:None
        self.onRelease = lambda x:None
        self.onEnter = lambda x:None
        self.onLeave = lambda x:None
        
        self.enable = True

        #self['bg'] = kwargs['bg']
        self.kwargs = kwargs
        #print(kwargs)

        for item in self.default:
            if item not in self.kwargs:
                self.kwargs[item] = self.default[item]
                
        self.make()
        self.grid()

    def enableEventCll(self):
        self.enable = True
    def disableEventCll(self):
        self.enable = False

    def isDisabled(self):
        return self.lbl.cget('state') == 'disabled'
    
    def bind(self, event, func, add=None):
        #print('BINDED',event,func)
        if event == '<ButtonPress-1>':
            self.onPress = func
        elif event == '<ButtonRelease-1>':
            self.onRelease = func
        elif event == '<Enter>':
            self.onEnter = func
        elif event == '<Leave>':
            self.onLeave = func
        else:
            #print('OTHEREVENT')
            self.bind_class(self.tagName, event, func)

    def make(self):
        self.lbl = Label(self.holder)
            
        """
        self.lbl = Label(
            self,text=self.kwargs['text']
            ,bg=self.kwargs['bg']
            )
        
        tags = self.lbl.bindtags()
        self.lbl.bindtags(tags+(self.tagName,))
        tags = self.bindtags()
        self.bindtags(tags+(self.tagName,))
        """
        self.addTag(self)
        self.addTag(self.lbl)
        self.addTag(self.holder)

        self.bind_class(self.tagName, '<ButtonPress-1>',self._press)
        self.bind_class(self.tagName, '<ButtonRelease-1>',self._release)
        self.bind_class(self.tagName, '<Enter>', self._enter)
        self.bind_class(self.tagName, '<Leave>', self._leave)
        #super(self.__class__,self).bind('<Enter>',self._enter)
        #super(self.__class__,self).bind('<Leave>',self._leave)

        self.config(**self.kwargs)

    def addTag(self, widget):
        tags = widget.bindtags()
        widget.bindtags(tags+(self.tagName,))
        
    def config(self,*args,**kwargs):
        #print('SELFKWARGS',self.kwargs)
        #kwargs = copy.copy(kwargs)
        for item in self.default:
            if item not in kwargs:
                if item in self.kwargs:
                    kwargs[item] = self.kwargs[item]
                else:
                    kwargs[item] = self.default[item]

        #print('FILL OLD KWARGS',kwargs)
        self.kwargs = copy.copy(kwargs)
        """
        self.kwargs copy is done here so that
        any unspecified args remain that way

        e.g. if you set self.kwargs['pressBg'] from None
        to kwargs['bg'], later on explicitly specifying bg
        will not result pressBg to follow suit, which is not
        expected button behavior

        so non specified arguments are left empty in self.kwargs
        but are filled in kwargs which get passed on to config
        """

        if kwargs['bg'] is None:
            bg = self.cget('bg')
            #print(bg,"BELIgirENT")
            kwargs['bg'] = bg

        if kwargs['hoverBg'] == None:
            kwargs['hoverBg'] = kwargs['bg']
        if kwargs['hoverFg'] == None:
            kwargs['hoverFg'] = kwargs['fg']
        if kwargs['pressBg'] == None:
            kwargs['pressBg'] = kwargs['bg']
        if kwargs['pressFg'] == None:
            kwargs['pressFg'] = kwargs['fg']

        if 'fg' not in kwargs:
            kwargs['fg'] = self.fg
        elif kwargs['fg'] is None:
            kwargs['fg'] = self.fg

        #print('FILL REMAINDER',kwargs)

        self.hoverBg = kwargs['hoverBg']
        self.hoverFg = kwargs['hoverFg']
        self.pressFg = kwargs['pressFg']
        self.pressBg = kwargs['pressBg']
        self.fg = kwargs['fg']

        self.border = kwargs['highlightthickness']
        del kwargs['highlightthickness']
        self.borderColor = kwargs['highlightbackground']
        del kwargs['highlightbackground']

        if 'onPress' in kwargs:
            self.onPress = kwargs['onPress']
            del kwargs['onPress']
        if 'onRelease' in kwargs:
            self.onRelease = kwargs['onRelease']
            del kwargs['onRelease']
        if 'onEnter' in kwargs:
            self.onEnter = kwargs['onEnter']
            del kwargs['onEnter']
        if 'onLeave' in kwargs:
            self.onLeave = kwargs['onLeave']
            del kwargs['onLeave']

        del kwargs['hoverBg']
        del kwargs['hoverFg']
        del kwargs['pressBg']
        del kwargs['pressFg']
        #print(kwargs)

        # print("Ppress-hover", self.pressed, self.hovered, kwargs)
        if self.pressed:
            kwargs['bg'] = self.pressBg
            kwargs['fg'] = self.pressFg
        elif self.hovered:
            kwargs['bg'] = self.hoverBg
            kwargs['fg'] = self.hoverFg

        # print(self.kwargs, kwargs)
        self.lbl.config(*args, **kwargs)
        self.holder.config(bg=kwargs['bg'])

        self['bg'] = self.borderColor
        self.holder.grid(
            row=100,column=100,sticky='nsew',
            padx=self.border,pady=self.border
            )

    def _press(self,event):
        self.pressed = True
        self.configColour(self.pressBg,self.pressFg)
        #print('PRESSED',self.pressed,self.hovered)
        event = self.configEvent(event)
        self.onPress(event)
            
    def _release(self,event):
        self.pressed = False
        #print('RELEASED',self.pressed,self.hovered)
        if self.hovered == False:
            #print('CHEAK FAlSE')
            self.configColour(self.kwargs['bg'], self.kwargs['fg'])
        else:
            #print('CHEAK TRUE')
            self.configColour(self.hoverBg, self.hoverFg)

        event = self.configEvent(event)
        self.onRelease(event)
            
    def _leave(self,event):
        self.hovered = False
        #print('LEAVE',self.pressed,self.hovered)
        if not self.pressed:
            self.configColour(self.kwargs['bg'], self.kwargs['fg'])

        event = self.configEvent(event)
        self.onLeave(event)
        
    def _enter(self,event):
        self.hovered = True
        #print('ENTER',self.pressed,self.hovered)
        if self.pressed == False:
            self.configColour(self.hoverBg, self.hoverFg)

        event = self.configEvent(event)
        self.onEnter(event)

    def configEvent(self,event):
        event.widget = self
        return(event)

    def configColour(self, bg, fg):
        if self.enable == True:
            #print('CONFIGURING COLOUR')
            self.lbl.config(bg=bg, fg=fg)
            self.holder.config(bg=bg)
            #self['bg'] = bg
        #self.update_idletasks()

    def grid(self,*args,**kwargs):
        #print('INITIING')
        frmKwargs = copy.deepcopy(kwargs)
        
        itemList = list(frmKwargs)
        for item in itemList:
            if item in ['ipadx','ipady']:
                del frmKwargs[item]

        #print(frmKwargs)
        self.Frame.grid(self,*args,**frmKwargs)

        itemList = list(kwargs)
        for item in itemList:
            if item in ['padx','pady','row','column']:
                del kwargs[item]

        itemList = list(kwargs)
        for item in itemList:
            if item in ['ipadx','ipady']:
                kwargs[item[1:]] = kwargs[item]
                del kwargs[item]
            else:
                del kwargs[item]

        #print(kwargs)
        self.lbl.grid(kwargs)
        self.lbl.grid(row=100,column=100)
        self.holder.rowconfigure(100,weight=1)
        self.holder.columnconfigure(100,weight=1)
        self.rowconfigure(100,weight=1)
        self.columnconfigure(100,weight=1)

    def getText(self):
        return self.lbl.cget("text")


class PlusFrame(Frame):
    def __init__(self,master,bindScroll=False):
        Frame.__init__(self,master)
        if bindScroll == True:
            self.bindScroll()
            
        self.grid()

    def bindScroll(self):
        self.onScroll = lambda x:None
        self.bind_all("<MouseWheel>", self.scrollHandler)
        if platform.system() == "Linux":
            self.bind_all("<Button-4>", self.scrollForward)
            super().bind_all("<Button-4>", self.scrollForward)
            self.bind_all("<Button-5>", self.scrollBackward)
            super().bind_all("<Button-5>", self.scrollBackward)

        super().bind_all("<MouseWheel>", self.scrollHandler)
        
    def center(self):
        self.update_idletasks()
        w = self.winfo_screenwidth()
        h = self.winfo_screenheight()
        size = tuple(
            int(a) for a in self.master.geometry()
            .split('+')[0].split('x')
            )
        x = w/2 - size[0]/2
        y = h/2 - size[1]/2
        self.master.geometry("+%d+%d"%(x,y))

    def addTag(self,widget,tagName):
        tags = widget.bindtags()
        assert(tagName not in tags)
        widget.bindtags(tags+(tagName,))

    def scrollForward(self, event, *args, **kwargs):
        event.delta = 120
        self.scrollHandler(event, *args, **kwargs)

    def scrollBackward(self, event, *args, **kwargs):
        event.delta = -120
        self.scrollHandler(event, *args, **kwargs)

    def scrollHandler(self, event, *args, **kwargs):
        #print(type(self).__name__)
        #print(self.onScroll)
        #print("EVENT DELTA", event.delta)
        self.onScroll(event, *args, **kwargs)

    def grid(self,*args,**kwargs):
        super().grid(*args,**kwargs)

    def pack(self,*args,**kwargs):
        super().pack(*args,**kwargs)

    def makeTestFrame(self):
        test = Toplevel(self)
        w, h = test.winfo_screenwidth(), test.winfo_screenheight()
        test.overrideredirect(1)
        test.geometry("%dx%d+0+0" % (w,h))
    
        test.withdraw()
        return(test)


class WidgetList(PlusFrame):
    ID = 0
    
    def __init__(self, master):
        PlusFrame.__init__(self,master)
        self['bg'] = 'white'

        self.WidLabel = WidLabelMaker.makeWidLabel()

        self.widgetCount = lambda: 0
        self.defaultWidget = lambda: None
        self.passive = False

        self.master.onScroll = self.onMouseWheel
        self.initialHeight = 266

        self.enableScroll = True
        self.pressed = False #person 'option' pressed
        self.entered = False #person 'option' entered

        self.bind('<Enter>',self.enter)
        self.bind('<Leave>',self.leave)

        self.dkType = 'dk.WidgetList'
        self.tagName = self.dkType+':'+str(self.ID)
        type(self).ID += 1
        
        self.make()
        self.grid(padx=(25, 0))

    def make(self):
        self.makeFrames()        
        self.lift(self.scrolly)
        self.scrolly.grid()
        print('SCROLL ALR SET')

    def exists(self,name):
        #print('EXISTS VARLIST',self.WidLabel.exists(name))
        return(self.WidLabel.exists(name))

    def acquire(self,nameOrFrame):
        return(self.WidLabel.acquire(nameOrFrame))

    def acqWidgetList(self):
        return(self.WidLabel.acqWidgetList())

    def acqWidgetDict(self):
        return(self.WidLabel.acqWidgetDict())

    def acqWidgetCount(self, showForgotten=False):
        return self.WidLabel.getWigetCount(showForgotten=showForgotten)

    def enter(self,event):
        self.entered = True
    def leave(self,event):
        self.entered = False

    def fillCnvHeight(self):
        if len(self.WidLabel.widgets) == 0:
            test = self.makeTestFrame()
            
            wrapFrame = Frame(test)
            wrapFrame.grid()
            pplFrame = self.makeWidLbl(wrapFrame)
            test.update_idletasks()
            width = wrapFrame.winfo_width()
            self.widHolder.config(width=width)
            wrapFrame.destroy()

    def delWidFrame(self,widget):
        #self.widList.delWidFrame(True,list(self.widList.widgets)[0][0])
        #print('DELCOMMENCE')
        
        for name in self.WidLabel.widgets:
            inWid = self.WidLabel.widgets[name]
            
            if inWid == widget:
                del self.WidLabel.widgets[name]
                widget.destroy()
                return
            elif inWid == widget.master:
                del self.WidLabel.widgets[name]
                widget.destroy()
                return

    def wipe(self):
        self.WidLabel.wipe()
        pass
        
        """
        keys = list(self.WidLabel.widgets.keys())
        
        for name in keys:
            self.WidLabel.widgets[name].destroy()
            del self.WidLabel.widgets[name]
        """

    def forgetAll(self):
        self.WidLabel.forgetAll()
            
    def setScrollRegion(self, passive=False):
        if not passive:
            self.update_idletasks()
            
        #print(self.widHolder.winfo_height(),'derps')
        #self.widHolderCnv.config(bg='green')
        #self.widHolder.config(bg='blue')
        #print(list(self.widgets)[0][0].winfo_width())
        #print(self.widHolder.winfo_width(),'derpettes')
        height = self.widHolderFrm.winfo_height()
        self.widHolderCnv.config(scrollregion=(0,0,0,height))

        self.widHolderCnv.config(width=self.widHolder.winfo_width())
        self.cheakIfScroll(frmHeight=height)

    def fillCnvWidth(self,width):
        self.widHolder.config(width=width)

    def moveUp(self, widLabel):
        rowMapping = self.WidLabel.getRowMap(showForgotten=False)
        row = widLabel.grid_info()['row']
        sortedRowList = sorted(list(rowMapping))
        print("LENASD", len(sortedRowList))
        listItemIndex = sortedRowList.index(row)

        if listItemIndex != 0:
            prevListItemRow = sortedRowList[listItemIndex - 1]
            prevListItem = rowMapping[prevListItemRow]
            prevListItem.grid(row=row)
            widLabel.grid(row=prevListItemRow)

            """
            prevID = prevListItem.widID
            nextID = widLabel.widID
            prevListItem.widID = nextID
            widLabel.widID = prevID
            """
            return True

        else:
            return False

    def moveDown(self, widLabel):
        rowMapping = self.WidLabel.getRowMap(showForgotten=False)
        row = widLabel.grid_info()['row']
        sortedRowList = sorted(list(rowMapping))
        listItemIndex = sortedRowList.index(row)
        print("LENASD", len(sortedRowList))

        if listItemIndex != len(sortedRowList)-1:
            prevListItemRow = sortedRowList[listItemIndex + 1]
            prevListItem = rowMapping[prevListItemRow]
            prevListItem.grid(row=row)
            widLabel.grid(row=prevListItemRow)

            """
            prevID = prevListItem.widID
            nextID = widLabel.widID
            prevListItem.widID = nextID
            widLabel.widID = prevID
            """
            return True

        else:
            return False

    def makeOrAcquire(self, index, *args, **kwargs):
        rowMap = self.WidLabel.getRowMap()
        rowList = sorted(rowMap.keys())

        if index >= len(rowList):
            return self.makeWidLbl(*args, **kwargs), True
        else:
            return rowMap[rowList[index]], False

    def makeWidLbl(
            self, frame=None, name=None,
            padx=2, pady=1
        ):
        #print(frame)
        if frame == None: wrapFrame = self.widHolder
        else: wrapFrame = frame
        
        widFrame = self.WidLabel(wrapFrame, name=name)
        widFrame.setMoveUp(self.moveUp)
        widFrame.setMoveDown(self.moveDown)
        #widFrame.config(bg='grey82')
        widFrame.autoGrid(padx=padx, pady=pady)
        # widFrame.grid(row=widFrame.widID, padx=padx, pady=pady)

        #self.scrolly.config(command=self.widHolderCnv.yview)

        """
        widFrame.bind('<Enter>',self.onHover)
        widFrame.bind('<Leave>',self.onLeave)
        widFrame.bind_class(
            widFrame.tagName,'<ButtonPress-1>',self.onPress
            )
        widFrame.bind_class(
            widFrame.tagName,'<ButtonRelease-1>',self.onRelease
            )

        #print(widFrame.widgets)
        #self.lift(self.scrolly)
        #self.setCnvHeight()
        """
        return widFrame

    def update(self):
        self.setCnvHeight()
        self.setScrollRegion()

    def passiveUpdate(self):
        self.setCnvHeight(passive=True)
        self.setScrollRegion(passive=True)
        
    def onRelease(self,event):
        self.pressed = False
        
    def onMouseWheel(self,event):
        # event.delta equantion is not cross-platform
        # WINDOWS ONLY
        
        if (self.entered and self.enableScroll) == True:
            self.widHolderCnv.yview("scroll",-event.delta//120,"units")

    def makeFrames(self):
        print('MAKE FRAMES')
        self.frame = Frame(self,bg='grey82')
        self.frame.grid(row=100,column=100,sticky='ns')
        self.rowconfigure(100,weight=1)
        
        self.canvasFrame = Frame(self.frame,bg='grey82')
        self.canvasFrame.grid(
            row=200,column=100#,padx=(0,30)
            ,sticky='ns'
            )
        self.frame.rowconfigure(200,weight=1)
        self.canvasFrame.bind('<Configure>',self.setCnvHeight)
        
        self.widHolderCnv = Canvas(
            self.canvasFrame, bd=0, highlightthickness=0,
            bg='grey82'
            )
        self.widHolderCnv.grid(row=100,column=100)
        self.widHolderFrm = Frame(self.widHolderCnv,bg='grey82')
        self.widHolderFrm.grid(row=100,column=100)
        self.widHolder = Frame(self.widHolderFrm,bg='grey82')
        self.widHolder.grid(row=100,column=100,pady=1)

        #self.rowconfigure(200,weight=1)
        self.widHolderCnv.create_window(
            (0,0),window=self.widHolderFrm,anchor='nw'
            )

        self.scrolly = ttk.Scrollbar(
            self,command=self.widHolderCnv.yview
            )
        self.widHolderCnv.config(
            yscrollcommand=self.scrolly.set
            ,height=self.initialHeight
            )

        self.scrolly.grid(
            row=100,column=2000,sticky='ns'
            ,padx=(10,0)
            )
        self.rowconfigure(100,weight=1)
        
        #print(self.scrolly)

    def setCnvHeight(self,event=None,passive=False):
        """
        grows the widHolderCnv when widFrame is expanded
        does not shrink widHolderCnv when widFrame itself shrinks

        setCnvHeight and setHeight could probably be refactored
        into a single function. However, (partial) window resizability
        support will be cut though thats likely not needed anyway
        """
        #print('SET CNV HEIGHT')
        if self.passive == False and passive == False:
            self.update_idletasks()

        if event == None:
            height = self.canvasFrame.winfo_height()
        else:
            height = event.height
            
        #self.widHolderCnv.config(height=height)
        #print(height)
        self.widHolderCnv.config(height=height)
        self.cheakIfScroll(cnvHeight=height)

    def cheakIfScroll(self,frmHeight=None,cnvHeight=None):
        #self.update_idletasks()
        """
        note to self:
        canvasFrame is parent widget to widHolderCnv
        canvasFrame configured to expand to excess space

        canvases (e.g. widHolderCnv) cannot expand to space
        so widHolderCnv is made as child of canvasFrame
        and canvasFrame <Configure> event is bound to
        self.setCnvHeight, which resizes widHolderCnv to new
        size of canvasFrame
        """
        if frmHeight == None:
            frmHeight = self.widHolderFrm.winfo_height()
        if cnvHeight == None:
            cnvHeight = self.canvasFrame.winfo_height()

        if cnvHeight >= frmHeight:
            #print('ENABLE SCROLL EEZ FALSE')
            self.enableScroll = False
        else:
            #print('ENABLE SCROLL EEZ TRUE')
            self.enableScroll = True


class WidLabelMaker(object):
    """
    WTF is static functions in a class
    doing in a static function in a class 
    """

    @staticmethod
    def makeWidLabel():
        class WidLabel(PlusFrame):
            widgets = {}
            maxWidID = 1000
            widID = 0
            
            def __init__(self, master, name=None):
                PlusFrame.__init__(self, master)
                self['bg'] = 'white'
                self.onMoveUp = lambda *args: None
                self.onMoveDown = lambda *args: None
                self.lastGridInfo = {}
                self.ID = self.widID

                self.forgotten = False
                self.make(name)
                self.grid(pady=0)

            def autoGrid(self, padx=0, pady=0):
                self.grid(row=self.ID * 10, padx=padx, pady=pady)

            def forget(self):
                if not self.forgotten:
                    self.lastGridInfo = self.grid_info()
                    # print("GRID INFO STORE", self.ID, self.lastGridInfo)
                    self.forgotten = True
                    self.grid_forget()

            def remember(self):
                self.forgotten = False
                self.grid(**self.lastGridInfo)

            def setMoveUp(self, func):
                self.onMoveUp = func
            def setMoveDown(self, func):
                self.onMoveDown = func
            def moveUp(self, *args):
                return self.onMoveUp(self)
            def moveDown(self, *args):
                return self.onMoveDown(self)

            def getWidgetByGridIndex(self, index, showForgotten=True):
                rowMap = WidLabel.getRowMap(showForgotten)
                rowList = sorted(rowMap)
                #print("ROWLOIS", rowList)
                widget = rowMap[rowList[index]]
                return widget

            def getGridIndex(self, showForgotten=True):
                rowMap = WidLabel.getRowMap(showForgotten)
                rowList = sorted(rowMap)
                row = self.grid_info()['row']
                return rowList.index(row)

            def getIntendedRow(self):
                if not self.forgotten:
                    return self.grid_info()['row']
                else:
                    # print("LAST GRID INFO", self.ID, self.lastGridInfo, self.forgotten)
                    return self.lastGridInfo['row']

            @staticmethod
            def getWigetCount(showForgotten=True):
                return len(WidLabel.getRowMap(showForgotten))

            @staticmethod
            def getRowMap(showForgotten=True):
                idList = WidLabel.acqWidgetList()
                rowMapping = {}

                for ID in idList:
                    widget = WidLabel.acquire(ID)
                    if not widget.forgotten or showForgotten:
                        row = widget.getIntendedRow()
                        rowMapping[row] = widget

                return rowMapping

            @staticmethod
            def getWidIdMap():
                idList = WidLabel.acqWidgetList()
                idMapping = {}

                for ID in idList:
                    widget = WidLabel.acquire(ID)
                    idMapping[ID] = widget

                return idMapping

            def make(self,name=None):
                #print("WIDLIST NAME:",name)
                #self.displayWidgets()
                if name != None:
                    assert type(name) == str
                    self.name = name
                else:
                    self.name = self.widID+1
                    
                assert self.name not in self.widgets
                self.widgets[self.name] = self
                self.tagName = type(self).__name__+':'+str(self.widID)
                assert len(self.widgets) < self.maxWidID

                ID = self.widID+1
                while ID in self.widgets:
                    ID = (ID+1) % self.maxWidID

                #print(ID)
                type(self).widID = ID
                    
                #self.holdFrame = Frame(self)
                #self.addTag(self.holdFrame,self.tagName)

            @staticmethod
            def wipe():
                for name in WidLabel.widgets:
                    # WidLabel.widgets[name].grid_forget()
                    WidLabel.widgets[name].destroy()
                    # WidLabel.widgets[name].smartDestroy()

                WidLabel.widgets = {}
                WidLabel.widID = 0

            @staticmethod
            def forgetAll():
                for name in WidLabel.widgets:
                    # WidLabel.widgets[name].grid_forget()
                    WidLabel.widgets[name].forget()
                    # WidLabel.widgets[name].smartDestroy()

            def smartDestroy(self):
                children = self.winfo_children()
                self.after(0, self.destroy)

            @staticmethod
            def acquire(nameOrFrame):
                widgets = WidLabel.widgets
                
                if type(nameOrFrame) in (str,int):
                    try:
                        return(widgets[nameOrFrame])
                    except KeyError:
                        return(None)
                    
                else:
                    for name in widgets:
                        if widgets[name] == nameOrFrame:
                            return(name)

                    return(None)
                        
            @staticmethod
            def exists(varFrame):
                # could take from acquire
                if type(varFrame) == str:
                    try:
                        WidLabel.widgets[varFrame]
                        return True
                    
                    except KeyError:
                        return False
                    
                else:
                    widgets = WidLabel.acqWidgetList()
                    for widget in widgets:
                        if widget == varFrame:
                            return(True)

                    return(False)

            def displayWidgets(self):
                print(self.acqWidgetList())

            @staticmethod
            def acqWidgetList():
                return list(WidLabel.widgets.keys())

            @staticmethod
            def acqWidgetDict():
                answer = {}
                names = list(WidLabel.widgets.keys())
                for name in names:
                    answer[name] = WidLabel.widgets[name].grid_info()

                return answer
    
            def remove(self):
                self.destroy()
                del self.widgets[self.name]

        return WidLabel


if __name__ == '__main__':
    root = Tk()
    def press(event):
        pass #print(event.widget,event.x,event.y)
        
    bttn = Button(
        root,text='hi',onPress=press,bg='red'
        ,pressBg='pink'#,hoverBg='green'
        ,highlightthickness = 4
        ,highlightbackground = 'blue'
        )
    bttn.grid(ipadx=22,ipady=5,padx=5)
    root.mainloop()
