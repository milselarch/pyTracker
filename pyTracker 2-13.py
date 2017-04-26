from tkinter import *
from tkinter import ttk
import time

import copy
import importlib

dk = importlib.__import__('dkinter 2-04')
grapher = importlib.__import__('grapher 0-04')
txtHistory = importlib.__import__('history parser 0-03')
InfoBox = importlib.__import__('InfoBox 0-01')

class app(dk.PlusFrame):
    def __init__(self, master):
        dk.PlusFrame.__init__(self, master, bindScroll=True)
        self.txtHistory = txtHistory.history()
        self.txtHistory.read()
        self.onScroll = self.onMouseWheel
        
        self.graphHeight = 500

        self['bg'] = 'white'
        self.make()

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
        
        self.graphFrame = Frame(self,bg='pink')
        self.graphFrame.grid(
            row=100,column=100,columnspan=200,sticky='nse'
            )
        self.rowconfigure(100, weight=1)
        self.columnconfigure(100, weight=1)
        
        self.graphFrame.update_idletasks()
        print('BLUB',self.graphFrame.winfo_width())
        
        self.graph = grapher.histGraph(self.graphFrame)
        self.graph.height = self.graphHeight
        self.graph.grid(row=200,column=100,sticky='nsew')
        self.graph.makeSlots(self.txtHistory)
        self.graph.onMasterClick = self.onCnvEnter

        self.topPad = Frame(self.graphFrame,bg='blue')
        self.topPad.grid(row=100,column=100,sticky='nsew')
        self.botPad = Frame(self.graphFrame,bg='red')
        self.botPad.grid(row=300,column=100,sticky='nsew')
        
        self.graphFrame.rowconfigure(100, weight=1)
        self.graphFrame.rowconfigure(300, weight=1)
        self.graphFrame.columnconfigure(200, weight=1)
        #self.graphFrame.columnconfigure(300, weight=0)
        
        self.hScrolly = ttk.Scrollbar(self.graphFrame,orient='horizontal')
        self.hScrolly.grid(row=300,column=100,sticky='sew')
        self.graph.setScrollBar(self.hScrolly)
        self.vScrolly = ttk.Scrollbar(self,orient='vertical')
        #self.vScrolly.grid(row=100,column=200,sticky='ns')

        self.midline = Frame(self,width=2,bg='grey96')
        self.midline.grid(
            row=100,column=200,rowspan=1000,sticky='ns'
            )
        
        self.infoBox = InfoBox.InfoBox(self)
        self.infoBox.populate(self.txtHistory[-1])
        self.infoBox.grid(
            row=100,column=300,sticky='ns'
            ,rowspan=300
            )
        #self.master.columnconfigure(300, weight=0)
        #self.master.rowconfigure(100, weight=0)

    def onCnvEnter(self,day):
        #print(day['date'])
        self.infoBox.populate(day)
        #self.infoBox.lbl1 = 

    def onSelectSlot(self,date):
        print(date)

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
    root.title('Productivity tracker v2.12')
    root = app(root)
    #root.grid()

    #colours = test()
    #print(sorted([colours[k] for k in colours]))
    
    root.mainloop()
