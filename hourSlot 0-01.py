from tkinter import *

import importlib
from PlusFrame import PlusFrame

import math
import random

class InfoBox(Frame):
    def __init__(self,master):
        Frame.__init__(self, master)
        self.make()
        self['bg'] = 'white'
        self.grid(sticky='nsew',padx=25,pady=30)

    def make(self):
        self.dateLbl = Label(
            self, text='27-7-2016', fg='grey42'
            , bg='white', font=('comic neue',16,'bold')
            )
        self.dateLbl.grid(column=100,sticky='w')
        
        self.varList = dk.WidgetList(self)
        self.varList.grid(
            row=200,column=100,sticky='nsw',pady=(15,0)
            ,padx=0
            )
    
        self.rowconfigure(200, weight=1)
        #self.columnconfigure(100, weight=1)
        
        for k in range(len(self.master.txtHistory[0]['slots'])):
            element = self.varList.makeWidLbl()
            frame = varLabel.VarLabel(element)
            frame.nameLabel.config(text='pyTracker')
            frame.valLabel.config(text=self.master.txtHistory[0]['slots'][k])
            frame.timeLabel.config(text=str(round(time.clock(),7)))
            frame.grid()

            element.frame = frame

        self.varList.update()
        

class VarLabel(Frame):    
    def __init__(self,master,*args,**kwargs):
        PlusFrame.__init__(self,master)
        self.name = None
        self['bg'] = 'white'
        self.strColor = '#00cc00'
        self.numColor = '#b300b3'
        self.boolColor = 'orange'
        self.font = ('comic neue',14,'bold') #('Verdana',14)

        self.make(*args,**kwargs)
        self.grid()

    def make(self,name='abc',data='meh',time=0,num=0):
        holdFrame = Frame(self,bg='white')
        
        self.nameLabel = Label(
            holdFrame,text=name,anchor='w'
            ,bg='white',width=20,fg='grey42',height=1
            ,font=self.font
            )
        self.nameLabel.grid(
            row=100,column=100,ipady=5,padx=(10,10)
            ,sticky='ew'
            )
        #self.addTag(self.nameLabel,self.tagName)

        self.update_idletasks()

        self.width = self.nameLabel.winfo_width()
        self.dataFrame = Frame(holdFrame,width=self.width,bg='white')
        
        self.dataFrame.grid(
            row=200,column=100,padx=(10,10)
            )
        #self.nameLabel.bind('<Configure>',self.scaleValLabel)
        
        self.valLabel = Label(
            self.dataFrame,bg='white',fg=self.numColor
            ,text=data,anchor='w'
            ,font=self.font,justify='left'
            ,wraplength=self.width-1
            )
        self.valLabel.grid(
            row=200,column=100
            ,columnspan=500
            ,sticky='ew'
            )

        #print('SELF WIDTH',self.width)
        self.update_idletasks()
        
        self.dataFrame.config(
            height = self.valLabel.winfo_height()
            ,width=self.width
            )
        self.dataFrame.grid_propagate(0)

        self.infoFrame = Frame(
            holdFrame,width=self.width,bg='white'
            )
        self.infoFrame.grid(
            row=300,column=100,sticky='ew',padx=10
            )

        self.timeLabel = Label(
            self.infoFrame,bg='white',fg='grey42'
            ,height=1,text=time
            ,anchor='w',font=self.font
            )
        self.timeLabel.grid(
            row=300,column=100,ipady=5,sticky='ew'
            )
        #self.addTag(timeLabel,self.tagName)

        self.numLabel = Label(
            self.infoFrame,bg='white',fg='grey42'
            ,height=1,text=num,font=self.font
            ,anchor='e'
            )
        self.numLabel.grid(
            row=300,column=200,sticky='e'
            )
        self.infoFrame.columnconfigure(200,weight=1)
        #self.addTag(self.numLabel,self.tagName)

        holdFrame.grid(row=100,column=100)

        #self.scrolly.config(command=self.varHolderCnv.yview)
        """
        for child in self.winfo_children():
            print(child,self.tagName)
            self.addTag(child,self.tagName)
        """     
        #holdFrame.bind('<Enter>',self.onHover)
        #holdFrame.bind('<Leave>',self.onLeave)
        #holdFrame.bind_class(tagName,'<ButtonPress-1>',self.onPress)
        #holdFrame.bind_class(tagName,'<ButtonRelease-1>',self.onRelease)

    """
    @staticmethod
    def exists(varFrame):
        widgets = VarLabel.acqWidgetList()
        for widget in widgets:
            if widget == varFrame:
                return(varFrame)

        return(False)

    def displayWidgets(self):
        print(self.acqWidgetList())

    @staticmethod
    def acqWidgetList():
        return(list(VarLabel.widgets.keys()))

    def remove(self):
        print('REMOVE',self.acqWidgetList())
        
        self.destroy()
        del self.widgets[self.name]

        print('REMOVE',self.acqWidgetList())

    """
        
