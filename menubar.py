from tkinter import *
from tkinter.filedialog import askopenfilename
from tkinter.filedialog import asksaveasfilename
from tkinter.filedialog import askopenfile
from tkinter.messagebox import showerror

"""
v0-10
------------------------------------
feature to add: display filenames
"""

class Menubar(Frame):
    def __init__(self,master,onOpen=lambda *args:None):
        Frame.__init__(self,master)
        self['bg'] = 'white'
        self.onOpen = onOpen
        self.make()
        self.grid(padx=10,pady=10)

    def make(self):
        # create a pulldown menu, and add it to the menu bar        
        self.filemenu = Menubutton(
            self, text="File", relief='flat'
            ,font=('Anson',18), bg='grey32', fg='white'
            ,activebackground='#1b9eea'
            ,activeforeground='white', bd=0
            )
        self.filemenu.grid(row=100,column=100,ipadx=10)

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
            label="import"
            )
        self.filemenu.menu.add_command(
            label="upload"
            )
        #self.add_cascade(label="File", menu=self.filemenu)

        self.nameLbl = Label(
            self, fg='grey32', bg='white', font=('Anson',20)
            )
        self.nameLbl.grid(row=100,column=200,padx=25)

    def setName(self,name):
        self.nameLbl.config(text=name)

    def openFile(self,*args):
        print(*args)
        filename = askopenfilename(
            parent=self,initialdir=''
            ,filetypes=[("Text files","*.txt")]
            )
        self.onOpen(filename)
        
