from tkinter import *
from tkinter.filedialog import askopenfilename
from tkinter.filedialog import asksaveasfilename
from tkinter.filedialog import askopenfile
from tkinter.messagebox import showerror

import importlib
dk = importlib.__import__('dkinter')

"""
v0-10
------------------------------------
feature to add: display filenames
"""

class Menubar(Frame):
    def __init__(
        self,master,
        onOpen=lambda *args:None,
        onHide=lambda *args: None,
        onRefresh=lambda *args: None,
        onDefault=lambda *args: None
        ):
        
        Frame.__init__(self,master)
        self['bg'] = 'white'

        self.onDefault = onDefault
        self.onRefresh = onRefresh
        self.onOpen = onOpen
        self.onHide = onHide
        
        self.make()
        self.grid(padx=10,pady=10)

    def make(self):
        # create a pulldown menu, and add it to the menu bar        
        self.filemenu = Menubutton(
            self, text="☰", relief='flat'
            ,font=('Anson',16), fg='grey32', bg='white'
            ,activebackground='white'
            ,activeforeground='#1b9eea', bd=0
            )
        self.filemenu.grid(row=100,column=100,padx=10,sticky='s')

        self.filemenu.menu = Menu(
            self.filemenu, tearoff = 0
            ,relief='flat', bd=0
            #,activerelief='flat'
            ,font=('Anson',16), bg='grey32', fg='white'
            )
        self.filemenu["menu"] = self.filemenu.menu
        mayoVar  = IntVar()
        ketchVar = IntVar()

        """
        self.filemenu.menu.add_checkbutton(
            label="open",command=self.onOpen
            )
        """
        
        self.filemenu.menu.add_command(
            label="open",command=self.openFile
            )
        self.filemenu.menu.add_command(
            label="default",command=self.onDefault
            )
        #self.add_cascade(label="File", menu=self.filemenu)

        self.nameLbl = Label(
            self, fg='grey32', bg='white', font=('Anson',12)
            )
        self.nameLbl.grid(row=100,column=200,padx=5)

        self.hider = dk.Button(
            self, font=('Anson',16, 'bold'), fg='grey32'
            , highlightcolor='white', bg='white'
            , hoverFg='#1b9eea', pressFg='#417aeb'
            )
        self.hider.bind('<ButtonRelease-1>', self.toggleHider)
        self.hider.grid(row=100, column=400, sticky='se', padx=(0,10))

        self.refresh = dk.Button(
            self, font=('Anson', 16, ''), fg='grey32'
            , highlightcolor='white', bg='white'
            , hoverFg='#1b9eea', pressFg='#417aeb', text="↻"
            )
        self.refresh.bind('<ButtonRelease-1>', self.onRefresh)
        self.refresh.grid(row=100, column=300, sticky='se', padx=(0,10))
        
        self.columnconfigure(300, weight=1)
        self.toggleHider()

    def toggleHider(self, *args):
        if self.hider.getText() == '⮜':
            self.hider.config(text='⮞')
            self.onHide(False)
        else:
            self.hider.config(text='⮜')
            self.onHide(True)

    def setName(self,name):
        self.nameLbl.config(text=name)

    def openFile(self,*args):
        print(*args)
        filename = askopenfilename(
            parent=self,initialdir=''
            ,filetypes=[("Text files","*.txt")]
            )
        self.onOpen(filename)
        
