from tkinter import *
from tkinter import ttk
import time

import copy
import importlib

"""
to-do list
------------------------------------
push code to github and remove versions
move backend to MySQL/SQlite
make comment edits updatable
port to PyQt5

v2-22
------------------------------------
add new menubar 0-10
send callback to update menubar filename display
"""

dk = importlib.__import__('dkinter')
grapher = importlib.__import__('grapher')
txtHistory = importlib.__import__('history parser')
InfoBox = importlib.__import__('InfoBox')
MenuBar = importlib.__import__('menubar')

class app(dk.PlusFrame):
    def __init__(self, master):
        dk.PlusFrame.__init__(self, master, bindScroll=True)
        self.txtHistory = txtHistory.History()
        self.txtHistory.read()
        self.onScroll = self.onMouseWheel

        self.hidden = False
        self.graphHeight = 500

        self['bg'] = 'white'
        self.make()
        self.menuFrame.setName(self.txtHistory.filename)
        self.graph.onMasterHover = self.onCnvEnter
        self.graph.onMasterClick = self.onCnvPress

        self.master.rowconfigure(0, weight=1)
        self.master.columnconfigure(0, weight=1)
        self.grid(sticky='nsew')
        
        self.update()
        self.master.minsize(1000,self.winfo_height())
        self.master.state('zoomed')

    def make(self):
        self.topline = Frame(self,height=2,bg='grey96')
        self.topline.grid(
            row=0,column=100,columnspan=1000,sticky='ew'
            )
        #self.columnconfigure(110, weight=1)

        self.topPad = Frame(self,bg='white')
        self.topPad.grid(row=90,column=100,sticky='nsew')
        self.botPad = Frame(self,bg='white')
        self.botPad.grid(row=110,column=100,sticky='nsew')
        self.rowconfigure(110, weight=1)
        self.rowconfigure(90, weight=1)
        
        self.graph = grapher.histGraph(self)
        self.graph.height = self.graphHeight
        self.graph.grid(row=100,column=100,sticky='nsew')
        self.graph.makeSlots(self.txtHistory)

        #self.rowconfigure(100, weight=1)
        self.columnconfigure(100, weight=1)
        
        self.hScrolly = ttk.Scrollbar(self,orient='horizontal')
        self.hScrolly.grid(row=200,column=100,sticky='ew')
        self.graph.setScrollBar(self.hScrolly)
        self.vScrolly = ttk.Scrollbar(self,orient='vertical')
        #self.vScrolly.grid(row=100,column=200,sticky='ns')

        self.midline = Frame(self,width=2,bg='grey96')
        self.midline.grid(
            row=0,column=200,rowspan=1000,sticky='ns'
            )
        
        self.infoBox = InfoBox.InfoBox(self)
        self.infoBox.populate(self.txtHistory[-1],lock=True)
        self.infoBox.grid(
            row=0,column=300,sticky='ns'
            ,rowspan=300
            )

        self.master.columnconfigure(300, weight=0)
        self.master.rowconfigure(100, weight=0)

        self.menuFrame = MenuBar.Menubar(
            self,self.openFile,self.onHide
            )

        self.menuFrame.config(bg='white')
        self.menuFrame.grid(
            row=1,column=100,sticky='ew'
            ,padx=10,pady=(10,0)
            )

    def onHide(self,hide):
        if hide == True:
            self.infoBox.grid_remove()
            self.midline.grid_remove()
        else:
            self.infoBox.grid()
            self.midline.grid()

    def openFile(self,filename):
        print(filename)
        self.txtHistory.read(filename)
        #print(self.txtHistory[-1])
        self.graph.reset()
        self.graph.makeSlots(self.txtHistory)

        if '/' in filename:
            filename = filename[filename.rindex('/')+1:]
        self.menuFrame.setName(filename)

    def onCnvEnter(self,day):
        #print(day['date'])
        #print(day != None)
        self.infoBox.populate(day)
        #self.infoBox.lbl1 =

    def onCnvPress(self,day):
        print(day != None)
        self.infoBox.populate(day,lock=True)
        #print('PRESS',day)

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

if __name__ == '__main__':    
    root = Tk()
    root.title('Productivity tracker v2.40')
    root = app(root)
    #root.grid()
    
    root.mainloop()

    
