from tkinter import *
from tkinter import ttk

import copy
import importlib

dk = importlib.__import__('dkinter 2-04')
grapher = importlib.__import__('grapher 0-03')
txtHistory = importlib.__import__('history parser 0-03')

class app(dk.PlusFrame):
    def __init__(self, master):
        dk.PlusFrame.__init__(self, master, bindScroll=True)
        self.txtHistory = txtHistory.history()
        self.onScroll = self.onMouseWheel
        
        self.graphHeight = 500

        #self['bg'] = 'blue'
        self.make()

        self.master.rowconfigure(0, weight=1)
        self.master.columnconfigure(0, weight=1)
        self.grid(sticky='nsew')
        
        self.update()
        self.master.minsize(1000,self.winfo_height())
        self.master.state('zoomed')

    def make(self):
        self.line = Frame(self,height=2,bg='grey96')
        self.line.grid(row=0,column=100,sticky='ew')
        self.graph = grapher.histGraph(self)
        self.graph.height = self.graphHeight
        self.graph.grid(row=100,column=100,sticky='nsew')
        days = self.txtHistory.read()
        self.graph.makeSlots(days)

        self.rowconfigure(100, weight=1)
        self.columnconfigure(100, weight=1)
        
        self.hScrolly = ttk.Scrollbar(self,orient='horizontal')
        self.hScrolly.grid(row=200,column=100,sticky='ew')
        self.graph.setScrollBar(self.hScrolly)
        self.vScrolly = ttk.Scrollbar(self,orient='vertical')
        #self.vScrolly.grid(row=100,column=200,sticky='ns')

        self.infoBox = Frame(self,width=100)
        self.infoBox.grid(row=200,column=200,sticky='ns')

    def onSelectSlot(self,date):
        print(date)

    def onMouseWheel(self,event):
        # event.delta equantion is not cross-platform
        #print(event)
        self.graph.onMouseWheel(event)

if __name__ == '__main__':    
    root = Tk()
    root.title('Productivity tracker v2.12')
    root = app(root)
    #root.grid()

    #colours = test()
    #print(sorted([colours[k] for k in colours]))
    
    root.mainloop()
