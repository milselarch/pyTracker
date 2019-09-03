from tkinter import *


class SettingsBox(Frame):
    def __init__(self, master):
        Frame.__init__(self, master)
        self.font = ("Anson", 16)

        self.wrapper = Frame(self, bg='white')
        self.wrapper.grid(
            row=100, column=100, padx=2, pady=2
        )

        self.innerWrapper = Frame(self.wrapper, bg='white')
        self.innerWrapper.grid(
            row=100, column=100, padx=5, pady=5
        )

        self.dateLbl = Label(
            self.innerWrapper, text='⚙ Server IP', fg='grey42'
            , bg='white', font=self.font
        )
        self.dateLbl.grid(row=0, column=200, sticky='w')

        self.ent1 = Entry(
            self.innerWrapper, font=self.font, bd=3,
            background='white', relief='flat',
            fg='grey32', selectbackground='grey72',
            highlightcolor='grey32'
        )
        self.ent1.grid(row=100, column=200, pady=(2, 0))

        self['bg'] = 'grey32'
        self.grid(padx=5, pady=5)
