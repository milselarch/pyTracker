from tkinter import *
from tkinter.filedialog import askopenfilename, asksaveasfilename
from tkinter.filedialog import asksaveasfile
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
        onDefault=lambda *args: None,
        onExport=lambda *args: None,
        onCreate=lambda *args: None,
        onExportDb=lambda *arg: None
    ):
        
        Frame.__init__(self,master)
        self['bg'] = 'white'

        self.onDefault = onDefault
        self.onExportDb = onExportDb
        self.onExport = onExport
        self.onCreate = onCreate
        self.onOpen = onOpen

        self.icons = []
        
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
            label="open file", command=self.openFile
            )
        self.filemenu.menu.add_command(
            label="open database", command=self.openDatabase
            )
        self.filemenu.menu.add_command(
            label="export txt", command=self.textExport
        )
        self.filemenu.menu.add_command(
            label="export db", command=self.dbExport
        )
        self.filemenu.menu.add_command(
            label="create sqlite", command=self.makeDatabase
        )
        self.filemenu.menu.add_command(
            label="default", command=self.onDefault
            )
        #self.add_cascade(label="File", menu=self.filemenu)

        self.nameLbl = Label(
            self, fg='grey32', bg='white', font=('Anson', 12)
            )
        self.nameLbl.grid(row=100, column=200, padx=5)

        self.midPadding = Frame(bg='white')
        self.midPadding.grid(row=100, column=300)
        self.columnconfigure(300, weight = 1)

    def onEnter(self, event):
        print(event.widget)

    def acquireColumn(self, icon):
        return 400 + self.icons.index(icon)

    def load(self, icons):
        if not (isinstance(icons, list) or isinstance(icons, tuple)):
            icons = (icons,)

        for icon in icons:
            self.icons.append(icon)
            #print("LOAD ICON")
            icon.load(self)
            #icon.bind_class(icon.tagName, '<Enter>', icon._enter)
            #icon.bind_class(icon.tagName, '<Leave>', icon._leave)
            #print(icon.tagNames)

    def setName(self,name):
        self.nameLbl.config(text=name)

    def openFile(self,*args):
        filename = askopenfilename(
            parent=self, initialdir=''
            ,filetypes=[("Text files", "*.txt")]
            )
        self.onOpen(filename)

    def openDatabase(self, *args):
        filename = askopenfilename(
            parent=self, initialdir=''
            , filetypes=[("SQlite files", "*.db")]
        )
        self.onOpen(filename)

    def textExport(self, *args):
        fileobj = asksaveasfile(
            parent=self, initialdir='',
            mode='w', defaultextension=".txt",
            filetypes=[("Text files", "*.txt")]
        )
        self.onExport(fileobj)

    def dbExport(self, *args):
        fileobj = asksaveasfilename(
            parent=self, initialdir='',
            defaultextension=".db",
            filetypes=[("SQlite files", "*.db")]
        )
        self.onExportDb(fileobj)

    def makeDatabase(self, *args):
        fileobj = asksaveasfilename(
            parent=self, initialdir='',
            defaultextension=".db",
            filetypes=[("SQlite files", "*.db")]
        )
        print(f'FILEOB {self.onCreate}')
        self.onCreate(fileobj)
