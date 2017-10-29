from tkinter import messagebox
from tkinter import *
import shelve
import re

import config

import importlib
#from PlusFrame import PlusFrame
txtHistory = importlib.__import__('history parser')
dk = importlib.__import__('dkinter')

#database['piorities'] = []
#database['re'] = {}
#database.sync()

#while True: pass

configInfo = config.config()
txtHistory = txtHistory.History()
txtHistory.read(configInfo.getDefaultFile())
database = shelve.open(configInfo["cheaklist-file"])
piorities = database['piorities']

scale = 0.5*(-1+5**0.5)
def frac(a,p): return (1-a)*(a**p)
print(scale)

"""
features
------------------------
add item
change piority up or down
calculate + show slot to focus on


things to do
------------------------
change piority by clicking item no.
change piority drag and drop
add descriptors to slot
add subitems/goals to slots
add projected timelines
add cheaklist for school stuff also
rename time slot
revert delete
show history changes
geolocation for activities
phone app to sync
add to pyTracker

  61.8%  60%
1 38.20% 40.00%
2 23.61% 24.00%
3 14.59% 14.40%
4 09.02% 08.64%
5 05.57% 05.18%
6 03.44% 03.11%
7 02.13% 01.87%
8 01.32% 01.12%
9 00.81% 00.40%
"""
    
def findSlotHours(searchName,regex=True):
    hours = 0
    startCounting = False
    
    for day in txtHistory:
        """
        if day.date == '27-11-2016':
            startCounting = True
        elif startCounting == False:
            continue
        """

        slots = day.encode()['timeSlots']
        for slot in slots:
            """
            #1 is slotname from polarity (+-) till colon
            #2 slotname from polarity (+-) till colon OR space
            exclusive
            """
            if ' ' in slot['name']: pattern = "[^-+].+(?=\:)"
            else: pattern = "([^+-:\s]+)(?:\s|:).*"

            matchName = re.search(pattern, slot['name'])

            if regex == True:
                #print(searchName, slot['name'])
                if re.search(searchName, slot['name']) != None:
                    print(day.date, slot['name'])
                    hours += slot['duration']

            elif matchName != None:
                matchName = matchName.group()
                if matchName == searchName:
                    hours += slot['duration']
                    #[^-+].+(?=\:)

            elif re.sub("[+-]", "", slot['name']) == searchName:
                hours += slot['duration']

        #print(slots)

    return hours

#findSlotHours(2)

class app(dk.PlusFrame):
    def __init__(self,master):
        dk.PlusFrame.__init__(self,master,bindScroll=True)
        self.onScroll = self.onMouseWheel
        #self['height'] = 200
        self.master['bg'] = 'yellow'
        self['bg'] = 'white'

        self.lblWidth = None
        self.make()

        self.master.state('zoomed')
        self.update_idletasks()
        width = self.winfo_width()
        height = self.master.winfo_height()
        #self.master.state('normal')

        self.master.minsize(width,height)
        print(width,height)
        self.master.geometry('{}x{}'.format(width,height))

        self.master.config(height=height,width=width)
        self.config(height=height,width=width)
        self.master.columnconfigure(100, weight=1)
        self.grid(row=100,column=100,sticky='nsew')

    def isParentOrEqual(self,parent,widget):
        #print(str(widget), str(parent))
        
        if str(parent) in str(widget):
            #print('YAS', str(parent).index(str(widget)) == 0)
            return(str(widget).index(str(parent)) == 0)

        return False

    def onMouseWheel(self,event):
        # event.delta equantion is not cross-platform
        wid = event.widget

        if self.isParentOrEqual(self.graph,wid):
            self.graph.onMouseWheel(event)

        elif self.isParentOrEqual(self.infoBox,wid):
            self.infoBox.onMouseWheel(event)
            
        #print('MALAO')

    def createListItem(self,name,re):
        element = self.cheakList.makeWidLbl()
        frame = HourLabel(element,name=name,re=re)
        frame.onPressUp = self.onListItemUp
        frame.onPressDown = self.onListItemDown
        frame.onCancel = self.onCancel
        
        if self.lblWidth == None:
            frame.nameLabel.update_idletasks()
            self.lblWidth = frame.nameLabel.winfo_width()
            #self.comments.config(width=self.lblWidth)
            #print('LBLWIDTH')
            
        frame.nameLabel.config(
            wraplength=self.lblWidth
            )
        frame.grid()
        element.frame = frame
        self.refreshPiority()
        return element

    def make(self):
        self.leftPad = Frame(self,bg='white')
        self.leftPad.grid(
            row=100,column=0,sticky='e'
            )
        self.columnconfigure(0, weight=1)

        self.rightPad = Frame(self,bg='white')
        self.leftPad.grid(
            row=100,column=999,sticky='w'
            )
        self.columnconfigure(999, weight=1)
        
        self.cheakList = dk.WidgetList(self)
        
        self.cheakList.grid(
            row=200,column=100,sticky='nsw',pady=(25,0)
            ,padx=25
            )
        self.rowconfigure(200, weight=1)

        for k in range(len(piorities)):
            task = piorities[k]
            
            if task in database['re']:
                re = database['re'][task]
                self.createListItem(task,re)
            else:
                self.createListItem(task,re=False)
                
            """
            status = '◐'
            frame.status.config(
                text=status
                )
            """

        #print(self.cheakList.acqWidgetDict())
        #print(self.cheakList.grid_info())
        self.sortByRow()
        self.cheakList.update()

        self.entryFrame = Frame(self,bg='grey82')
        self.entryFrame.grid(
            row=300,column=100,sticky='ew'
            ,padx=25,pady=(11,6)
            )
        self.padFrame = Frame(self.entryFrame,bg='white')
        self.padFrame.pack(padx=2,pady=2,fill=BOTH)
        self.entry = Entry(
            self.padFrame,relief='flat',fg='grey42'
            ,font=('Ubuntu mono',12,'bold')
            )
        self.entry.pack(padx=4,pady=4,fill=BOTH)

        self.addFrame = Frame(self,bg='white')
        self.addFrame.grid(
            row=400,column=100,sticky='ew'
            ,pady=(0,25),padx=25
            )

        self.addBttn = dk.Button(
            self.addFrame,text='Add',font=('Ubuntu Mono',15)
            ,bg='grey32',fg='grey96',pressBg='#1b9eea',pressFg='white'
            ,hoverBg='#3d71ff'
            #,onPress=self.increment
            ,onRelease = self.addItem
            ,relief='flat'
            )
        self.addFrame.columnconfigure(100,weight=1)
        self.addBttn.grid(
            row=100,column=100,sticky='ew',
            ipadx=3,ipady=3
            )

        self.reBttn = dk.Button(
            self.addFrame,text='txt',font=('Ubuntu Mono',15)
            ,bg='#6699FF',fg='grey96',pressBg='#3d71ff'
            ,pressFg='white'
            ,hoverBg='#4f84ef'
            #,onPress=self.increment
            ,onRelease = self.swapRe
            ,relief='flat'
            )
        self.reBttn.re = False
        self.reBttn.grid(
            row=100,column=200,sticky='ew',
            padx=(5,0),ipadx=3,ipady=3
            )

    def swapRe(self,*args):
        self.reBttn.re = not self.reBttn.re

        if self.reBttn.re == True:
            self.reBttn.config(
                bg='#6fd893',fg='grey96',pressBg='#6cd1a2',
                pressFg='white',hoverBg='#5fc1ae',
                text='re^'
            )
        else:
            self.reBttn.config(
                bg='#6699FF',fg='grey96',pressBg='#3d71ff',
                pressFg='white',hoverBg='#4f84ef',
                text='txt'
            )
        
    def refreshPiority(self):
        rowMapping = self.sortByRow()
        rowList = sorted(list(rowMapping))
        isset = False

        for k in range(len(rowList)-1):
            frame = rowMapping[rowList[k]].frame
            nowTime = frame.hours
            nextTime = rowMapping[rowList[k+1]].frame.hours

            isImportant = nowTime*scale <= nextTime
            #print(nowTime, scale*nextTime, isImportant)
            #isImportant &= scale*nextTime >= 1
            
            if isImportant and isset == False:
                frame.setImportant(True)
                isset = True
            else:
                frame.setImportant(False)
        
        if isset == False:
            try:
                frame = rowMapping[rowList[-1]].frame
                frame.setImportant(True)
            except IndexError:
                pass

        for k in range(len(rowList)):
            #print(rowMapping[rowList[k]].frame.name)
            frame = rowMapping[rowList[k]].frame
            frame.setIndex(k+1)

    def sortByRow(self):
        idList = self.cheakList.acqWidgetList()
        rowMapping = {}

        for ID in idList:
            widget = self.cheakList.acquire(ID)
            row = widget.grid_info()['row']
            rowMapping[row] = widget
            
        return(rowMapping)

    def addItem(self,*args):
        slot = self.entry.get().strip()
        isUnique = slot not in database['piorities'] 
        
        if isUnique and slot != '' and '\n' not in slot:
            piorities = database['piorities'] + [slot]
            database['piorities'] = piorities

            re = database['re']
            re[slot] = self.reBttn.re
            database['re'] = re
            #print(
            database.sync()
            
            #print(database['piorities'], database['re'])
            self.createListItem(slot,self.reBttn.re)
            self.cheakList.update()

            self.refreshPiority()

    def onListItemUp(self,listItem):
        rowMapping = self.sortByRow()
        row = listItem.grid_info()['row']
        #print(row,list(rowMapping))

        sortedRowList = sorted(list(rowMapping))
        listItemIndex = sortedRowList.index(row)
        
        if listItemIndex != 0:
            prevListItemRow = sortedRowList[listItemIndex-1]
            prevListItem = rowMapping[prevListItemRow]
            prevListItem.grid(row=row)

            piorities = database['piorities']
            listItem.grid(row=prevListItemRow)
            dbIndex = piorities.index(listItem.frame.name)
            temp = piorities[dbIndex-1]
            piorities[dbIndex-1] = piorities[dbIndex]
            piorities[dbIndex] = temp

            database['piorities'] = piorities
            database.sync()

            self.refreshPiority()
        
    def onListItemDown(self,listItem):
        rowMapping = self.sortByRow()
        row = listItem.grid_info()['row']
        print(row,list(rowMapping))

        sortedRowList = sorted(list(rowMapping))
        listItemIndex = sortedRowList.index(row)
        
        if listItemIndex != len(sortedRowList)-1:
            prevListItemRow = sortedRowList[listItemIndex+1]
            prevListItem = rowMapping[prevListItemRow]
            prevListItem.grid(row=row)

            piorities = database['piorities']
            listItem.grid(row=prevListItemRow)
            dbIndex = piorities.index(listItem.frame.name)
            temp = piorities[dbIndex+1]
            piorities[dbIndex+1] = piorities[dbIndex]
            piorities[dbIndex] = temp

            database['piorities'] = piorities
            database.sync()

            self.refreshPiority()

    def onCancel(self,listItem):
        message = "delete %s?" % listItem.frame.name
        if messagebox.askokcancel("Delete", message) == False:
            return
            
        self.cheakList.delWidFrame(listItem)
        piorities = database['piorities']
        piorities.remove(listItem.frame.name)
        
        if listItem.frame.name in database['re']:
            del database['re'][listItem.frame.name]
            
        database['piorities'] = piorities
        database.sync()

        self.cheakList.update()
        print(database['piorities'])
        self.refreshPiority()

class HourLabel(dk.PlusFrame):    
    def __init__(self,master,*args,**kwargs):
        dk.PlusFrame.__init__(self,master)
        self.name = None
        self['bg'] = 'white'
        self.strColor = '#00cc00'
        self.numColor = '#b300b3'
        self.boolColor = 'orange'

        self.index = 0
        self.hours = 0
        
        self.font = ('Ubuntu',14)
        self.hourFont = ('Ubuntu Mono bold',12)
        self.arrowFont = ('Ubuntu',10)
        
        self.onPressUp = lambda *args: None
        self.onPressDown = lambda *args: None
        self.onCancel = lambda *args: None
        #('comic neue',14,'bold') #('Verdana',14)

        self.make(*args,**kwargs)
        self.grid()

    def make(
        self,name='abc',data='meh',
        index=0,time=0,num=0,
        re=False
        ):
        holdFrame = Frame(self,bg='white')
        self.holdFrame = holdFrame
        self.name = name
        self.hours = findSlotHours(name, re)
        self.index = index
        self.re = re

        dataFrame = Frame(holdFrame,bg='white')
        dataFrame.grid(
            row=100,column=100,pady=5,padx=(10,10)
            ,sticky='ew'
            )
        self.nameLabel = Label(
            dataFrame,text=name,anchor='w'
            ,bg='white',width=20,fg='grey42'
            #,wrapLength=20
            ,justify='left'
            ,font=self.font
            )
        self.nameLabel.grid(
            row=100,column=100
            )
        """
        self.hourFrame = Frame(dataFrame,background='grey92')
        self.hourFrame.grid(
            row=200,column=100,sticky='w'
            )
        """

        statusFrame = Frame(dataFrame,bg='white')
        statusFrame.grid(
            row=200,column=100
            ,sticky='ew'
            )
        self.piority = dk.Label(
            statusFrame,text='▸',font=self.hourFont
            ,bg='white',fg='grey82'#,fg='#4f84ef'
            )
        self.piority.grid(row=100,column=100)
        self.cancelBttn = dk.Button(
            statusFrame,text='X',bg='white',fg='grey42'
            ,font=self.hourFont,pressFg='#eb4168'
            ,hoverFg='#ffb352'
            ,onRelease=self._cancel
            )
        self.cancelBttn.grid(
            row=100,column=200,sticky='w'
            )
        self.hoursLabel = Label(
            statusFrame,bg='white'
            ,relief='flat',font=self.hourFont
            ,fg='grey42',text=self.hours
            )
        self.hoursLabel.grid(row=100,column=300,sticky='w')
        
        self.midSpace = Frame(statusFrame,bg='white')
        self.midSpace.grid(row=100,column=1900,sticky='ew')
        statusFrame.columnconfigure(1900,weight=1)
        
        self.listNo = dk.Button(
            statusFrame,text='#'+str(self.index)
            ,bg='#6699FF',fg='white',pressBg='#3d71ff'
            ,hoverBg='#4f84ef'
            ,font=self.hourFont
            )

        if self.re == True:
            self.listNo.config(
                bg='#6fd893',fg='grey96',pressBg='#6cd1a2',
                pressFg='white',hoverBg='#5fc1ae'
            )            
        else:
            self.listNo.config(
                bg='#6699FF',fg='grey96',pressBg='#3d71ff',
                pressFg='white',hoverBg='#4f84ef'
            )

        self.listNo.grid(row=100,column=2000,sticky='w',padx=(10,0))

        self.control = Frame(holdFrame)
        self.control.grid(
            row=100,column=200
            ,sticky='ew'
            ,padx=(0,5)
            )
        self.upArrow = dk.Button(
            self.control
            ,bg='white',width=2
            ,fg='grey42'
            ,hoverFg='#6699FF'
            ,pressFg='#3d71ff'
            #,wrapLength=20
            ,justify='left'
            ,font=self.arrowFont,text='▲'
            ,onPress=self._pressUp
            )
        self.upArrow.grid(row=100,column=100)

        self.downArrow = dk.Button(
            self.control
            ,bg='white',width=2
            ,fg='grey42'
            ,hoverFg='#6699FF'
            ,pressFg='#3d71ff'
            #,wrapLength=20
            ,justify='left'
            ,font=self.arrowFont,text='▼'
            ,onPress=self._pressDown
            )
        self.downArrow.grid(row=200,column=100)

        #self.addTag(self.nameLabel,self.tagName)
        """
        self.update_idletasks()

        self.width = self.nameLabel.winfo_width()
        self.nameLabel.config(
            wraplength=self.width
            )
        """
        holdFrame.grid(row=100,column=100)

    def setIndex(self,index):
        self.index = index
        self.listNo.config(text='#'+str(self.index))

    def setImportant(self,value):
        assert value in (True,False)
        if value == True:
            self.piority.config(fg='#4f84ef')
        else:
            self.piority.config(fg='grey82')

    def _pressUp(self,*args,**kwargs):
        self.onPressUp(self.master)
    def _pressDown(self,*args,**kwargs):
        self.onPressDown(self.master)

    def _cancel(self,*args,**kwargs):
        self.onCancel(self.master)


if __name__ == '__main__':
    root = Tk()
    root.title('piorities')
    root = app(root)
    root.mainloop()

    #why does removal of root.mainloop
    #decrease performance dramatically?
