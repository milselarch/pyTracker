from tkinter import *
import importlib

dk = importlib.__import__('dkinter')


class SettingsBox(Frame):
    def __init__(self, master, pyTracker):
        Frame.__init__(self, master)
        self.pyTracker = pyTracker
        self.font = ("Anson", 16)
        self.bttnFont = ("Anson", 18)


        self.wrapper = Frame(self, bg='white')
        self.wrapper.grid(
            row=100, column=100, padx=2, pady=2
        )

        self.innerWrapper = Frame(self.wrapper, bg='white')
        self.innerWrapper.grid(
            row=100, column=100, padx=9, pady=9
        )

        self.dateLbl = Label(
            self.innerWrapper, text='⚙ Server IP / Password',
            fg='grey42', bg='white', font=self.font
        )
        self.dateLbl.grid(row=0, column=200, sticky='w')

        self.serverEntry = Entry(
            self.innerWrapper, font=self.font, bd=3,
            background='white', relief='flat',
            fg='grey32', selectbackground='grey72',
            highlightcolor='#417aeb', highlightthickness=2
        )
        self.serverEntry.grid(row=100, column=200, pady=(2, 0))

        self.passwordEntry = Entry(
            self.innerWrapper, font=self.font, bd=3,
            background='white', relief='flat',
            fg='grey32', selectbackground='grey72',
            highlightcolor='#417aeb', highlightthickness=2,
            show="*"
        )
        self.passwordEntry.grid(row=200, column=200, pady=(2, 0))

        self.connectBttn = dk.Button(
            self.innerWrapper, text='Connect', bg='grey42', fg='white',
            font=self.bttnFont, hoverBg='#1b9eea', pressBg='#417aeb',
            onRelease=self.onConnect
        )
        self.connectBttn.grid(
            row=300, column=200, pady=(2, 0),
            ipady=(2, 3), sticky='ew'
        )

        self['bg'] = 'grey32'
        self.grid(padx=5, pady=5)

    def onConnect(self, *args):
        pass
