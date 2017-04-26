from tkinter import *

import importlib
#from PlusFrame import PlusFrame
dk = importlib.__import__('dkinter 2-05')

class app(dk.PlusFrame):
    def __init__(self,master):
        dk.PlusFrame.__init__(self,master,bindScroll=True)
        self.onScroll = self.onMouseWheel
        #self['height'] = 200

        self.master.resizable(width=False, height=False)
        self.lblWidth = None
        self.make()

        self.update_idletasks()
        width = self.winfo_width()
        print(self.winfo_width())
        self.master.geometry('{}x{}'.format(width,500))

        #self.master.config(height=500)
        self.config(height=500)
        #self.master.rowconfigure(100, weight=0)
        self.grid(row=100,column=100,sticky='ns')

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

    def make(self):
        self.cheakList = dk.WidgetList(self)
        
        self.cheakList.grid(
            row=200,column=100,sticky='nsw',pady=(15,0)
            ,padx=0
            )
        self.rowconfigure(200, weight=1)

        for k in range(20):
            element = self.cheakList.makeWidLbl()
            frame = HourLabel(element,name=str(k**2)[::-1])
            frame.onPressUp = self.onListItemUp
            frame.onPressDown = self.onListItemDown
            
            if self.lblWidth == None:
                frame.nameLabel.update_idletasks()
                self.lblWidth = frame.nameLabel.winfo_width()
                #self.comments.config(width=self.lblWidth)
                #print('LBLWIDTH')
                
            frame.nameLabel.config(
                wraplength=self.lblWidth
                )
            frame.grid()

            """
            status = '◐'
            frame.status.config(
                text=status
                )
            """
            element.frame = frame

        #print(self.cheakList.acqWidgetDict())
        #print(self.cheakList.grid_info())
        self.sortByRow()
        self.cheakList.update()

    def sortByRow(self):
        idList = self.cheakList.acqWidgetList()
        rowMapping = {}

        for ID in idList:
            widget = self.cheakList.acquire(ID)
            row = widget.grid_info()['row']
            rowMapping[row] = widget
            
        return(rowMapping)

    def onListItemUp(self,listItem):
        rowMapping = self.sortByRow()
        row = listItem.grid_info()['row']
        print(row,list(rowMapping))

        sortedRowList = sorted(list(rowMapping))
        listItemIndex = sortedRowList.index(row)
        
        if listItemIndex != 0:
            prevListItemRow = sortedRowList[listItemIndex-1]
            prevListItem = rowMapping[prevListItemRow]
            prevListItem.grid(row=row)

            listItem.grid(row=prevListItemRow)
        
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

            listItem.grid(row=prevListItemRow)

class HourLabel(dk.PlusFrame):    
    def __init__(self,master,*args,**kwargs):
        dk.PlusFrame.__init__(self,master)
        self.name = None
        self['bg'] = 'white'
        self.strColor = '#00cc00'
        self.numColor = '#b300b3'
        self.boolColor = 'orange'
        self.font = ('Ubuntu',14)
        self.arrowFont = ('Ubuntu',10)
        self.onPressUp = lambda *args: None
        self.onPressDown = lambda *args: None
        #('comic neue',14,'bold') #('Verdana',14)

        self.make(*args,**kwargs)
        self.grid()

    def make(self,name='abc',data='meh',time=0,num=0):
        holdFrame = Frame(self,bg='white')
        self.holdFrame = holdFrame
        
        self.nameLabel = Label(
            holdFrame,text=name,anchor='w'
            ,bg='white',width=20,fg='grey42'
            #,wrapLength=20
            ,justify='left'
            ,font=self.font
            )
        self.nameLabel.grid(
            row=100,column=100,ipady=5,padx=(10,10)
            ,sticky='ew'
            )

        """
        self.status = Label(
            holdFrame,anchor='w'
            ,bg='white',width=2,fg='grey42'
            #,wrapLength=20
            ,justify='left'
            ,font=self.font,text='▲'
            )
        self.status.grid(
            row=100,column=200,ipady=5,padx=(0,10)
            ,sticky='ew'
            )
        """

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

    def _pressUp(self,*args,**kwargs):
        self.onPressUp(self.master)
    def _pressDown(self,*args,**kwargs):
        self.onPressDown(self.master)


if __name__ == '__main__':
    root = Tk()
    root = app(root)
    root.mainloop()

    #why does removal of root.mainloop
    #decrease performance dramatically?
