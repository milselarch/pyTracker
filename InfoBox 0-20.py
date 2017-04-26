from tkinter import *
import tkinter

from PIL import ImageTk, Image

import importlib
#from PlusFrame import PlusFrame
dk = importlib.__import__('dkinter 2-05')
render = importlib.__import__('renderer 0-01')

import math
import random
import time

class InfoBox(Frame):
    def __init__(self,master):
        Frame.__init__(self, master)
        self.lockDay = None
        self.date = None
        self.lblWidth = None
        self.make()

        self['bg'] = 'white'
        self.grid(sticky='nsew',padx=25,pady=30)

    def onMouseWheel(self,event):
        #print(str(self.hourList))
        self.hourList.onMouseWheel(event)

    def make(self):
        self.dateLbl = Label(
            self, text='27-7-2016', fg='grey42'
            , bg='white', font=('Ubuntu',16)
            )
        self.dateLbl.grid(column=100,sticky='w',padx=(10,0))
        
        self.hourList = dk.WidgetList(self)
        #self.hourList.passive = True
        
        self.hourList.grid(
            row=200,column=100,sticky='nsw',pady=(15,0)
            ,padx=0
            )
        self.rowconfigure(200, weight=1)

        self.commentWrapper = Frame(self,bg='white')
        self.commentBox = Frame(self.commentWrapper,bg='grey82')
        self.commentWhite = Frame(self.commentBox,bg='white')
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
            self.commentWrapper,command=self.comments.yview
            )
        self.comments.config(
            yscrollcommand=self.scrollComment.set
            )
        self.scrollComment.grid(
            row=100,column=200,sticky='nse'
            ,padx=(10,0)
            )
        self.commentWrapper.grid(
            row=300,column=100,pady=(14,0),sticky='ew'
            )

    def populate(self,day,lock=False):
        self.imageCache = []
        
        if day == None:
            day = self.lockDay
        elif lock == True:
            self.lockDay = day

        #if self.lockDay == None and self.day
                
        if day.date != self.date:
            self.date = day.date
            self.dateLbl.config(text=day.date.replace('-','/'))
            self.hourList.wipe()
            
            for k in range(len(day.getSlots())):
                element = self.hourList.makeWidLbl()
                frame = HourLabel(element)
                
                if self.lblWidth == None:
                    frame.nameLabel.update_idletasks()
                    self.lblWidth = frame.nameLabel.winfo_width()
                    #self.comments.config(width=self.lblWidth)

                slot = day.getSlots()[k]

                if slot['surplus'] == 1:
                    if slot['name'] == 'socialised':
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
                    
                frame.nameLabel.config(
                    text=day.getSlots()[k]['name']
                    ,wraplength=self.lblWidth
                    )
                frame.grid()

                if slot['duration'] == 1:
                    frame.status.config(text='●', fg=labelColor)
                elif slot['duration'] == 0.5:
                    frame.status.config(text='◐', fg=labelColor)
                else:
                    secs = int(slot['duration']*3600)
                    #image = ImageTk.PhotoImage(render.makeImage(secs))
                    #print(image)

                    frame.status.seconds = secs
                    frame.status.labelColor = labelColor
                        
                    frame.status.config(text=' ', fg='black')
                    frame.status.bind('<Configure>', self.onResize)
                    #frame.image = image

                element.frame = frame

            self.hourList.update()
            self.comments.delete('0.0',END)
            self.comments.insert(END,'\n'.join(day.reasons))

    def onResize(self, event):
        #print('E', event.width, event.height)
        secs = event.widget.seconds
        image = ImageTk.PhotoImage(render.makeVerticalImage(
            seconds = secs,
            width = event.width,
            height = event.height//3,
            fill = event.widget.labelColor
            ))

        #print(image.width(), image.height())

        event.widget.image = image
        event.widget.config(
            width=event.width, height=event.height
            ,image=image
            ,anchor='center'
            )
        #event.widget['text'] = ''

        event.widget.bind('<Configure>', lambda *args: None)


class HourLabel(dk.PlusFrame):    
    def __init__(self,master,*args,**kwargs):
        dk.PlusFrame.__init__(self,master)
        self.name = None
        self['bg'] = 'white'
        self.strColor = '#00cc00'
        self.numColor = '#b300b3'
        self.boolColor = 'orange'
        self.font = ('Ubuntu',14)
        #('comic neue',14,'bold') #('Verdana',14)

        self.make(*args,**kwargs)
        self.grid()

    def make(self,name='abc',data='meh',time=0,num=0):
        holdFrame = Frame(self,bg='white')
        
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
        
        self.status = Label(
            holdFrame,anchor='w'
            ,bg='white',width=2,fg='grey42'
            #,wrapLength=20
            ,borderwidth=0
            ,justify='left'
            ,font=self.font
            )
        self.status.grid(
            row=100,column=200,ipady=5,padx=(0,10)
            ,sticky='ew'
            )

        #self.addTag(self.nameLabel,self.tagName)
        """
        self.update_idletasks()

        self.width = self.nameLabel.winfo_width()
        self.nameLabel.config(
            wraplength=self.width
            )
        """
        holdFrame.grid(row=100,column=100)
