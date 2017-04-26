from tkinter import *
from tkinter.filedialog import askopenfilename
from tkinter.filedialog import asksaveasfilename
from tkinter.filedialog import askopenfile
from tkinter.messagebox import showerror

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
        self.filemenu.grid(ipadx=10)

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

    def openFile(self,*args):
        print(*args)
        filename = askopenfilename(
            parent=self,initialdir=''
            ,filetypes=[("Text files","*.txt")]
            )
        self.onOpen(filename)
        
        
