from tkinter import *
from tkinter import messagebox
import importlib

dk = importlib.__import__('dkinter')
CmdTypes = importlib.__import__('CmdTypes')
Q_TYPES = CmdTypes.CmdTypes


class SettingsBox(Frame):
    def __init__(self, master, pyTracker, history):
        Frame.__init__(self, master)
        self.pyTracker = pyTracker
        self.history = history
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

        self.serverVar = StringVar()
        self.serverVar.trace('w', self.validate)
        self.usernameVar = StringVar()
        self.usernameVar.trace('w', self.validate)
        self.passwordVar = StringVar()
        self.passwordVar.trace('w', self.validate)

        self.dateLbl = Label(
            self.innerWrapper, text='⚙ Server / Username / Password',
            fg='grey42', bg='white', font=self.font
        )
        self.dateLbl.grid(row=0, column=200, sticky='w')

        self.serverEntry = Entry(
            self.innerWrapper, font=self.font, bd=3,
            background='white', relief='flat',
            fg='grey32', selectbackground='grey72',
            highlightcolor='#417aeb', highlightthickness=2,
            width=26, textvariable=self.serverVar
        )
        self.serverEntry.grid(row=100, column=200, pady=(2, 0))

        self.usernameEntry = Entry(
            self.innerWrapper, font=self.font, bd=3,
            background='white', relief='flat',
            fg='grey32', selectbackground='grey72',
            highlightcolor='#417aeb', highlightthickness=2,
            width=26, textvariable=self.usernameVar
        )
        self.usernameEntry.grid(row=150, column=200, pady=(2, 0))

        self.passwordEntry = Entry(
            self.innerWrapper, font=self.font, bd=3,
            background='white', relief='flat',
            fg='grey32', selectbackground='grey72',
            highlightcolor='#417aeb', highlightthickness=2,
            show="*", width=26, textvariable=self.passwordVar
        )
        self.passwordEntry.grid(row=200, column=200, pady=(2, 0))

        self.connectBttn = dk.Button(
            self.innerWrapper, text='Connect', bg='grey42', fg='white',
            font=self.bttnFont, hoverBg='#1b9eea', pressBg='#417aeb',
            onRelease=self.onConnectPress
        )
        self.connectBttn.grid(
            row=300, column=200, pady=(2, 0),
            ipady=(2, 3), sticky='ew'
        )

        self.defaultBorderCll = 'grey32'
        self.errorBorderCll = '#f44034'
        self['bg'] = self.defaultBorderCll

        self.validate()
        self.grid(padx=5, pady=5)

    def loadHistory(self, history):
        self.history = history

    def validate(self, *args, **kwargs):
        server = self.serverVar.get().strip()
        username = self.usernameVar.get().strip()
        password = self.passwordVar.get()

        if self.history is None:
            self.connectBttn.config(state='disabled')
        elif not self.history.isAuthenticated():
            if server == "" or username == "" or password == "":
                self.connectBttn.config(state='disabled')
            else:
                self.connectBttn.config(state='normal')

    def onConnectPress(self, *args):
        server = self.serverEntry.get()
        username = self.usernameEntry.get()
        password = self.passwordEntry.get()

        self.pyTracker.putRequest({
            'cmd': Q_TYPES.LOGIN, 'callback': self.afterConnect,
            'username': username, 'password': password,
            'server': server
        }, True)

    def afterConnect(self, response):
        print("ADT-CCC", response)
        if response['error'] is not False:
            self['bg'] = self.errorBorderCll
            messagebox.showerror("Connect Error!", response['error'])
            return

        request = response['request']
        payload = response['payload']
        responseJson = payload.json()
        print("RJSON", responseJson)

        if responseJson['error'] is True:
            self['bg'] = self.errorBorderCll
            errormsg = responseJson['msg']

            if request['cmd'] == Q_TYPES.LOGIN:
                messagebox.showerror("Login Error!", errormsg)
            else:
                messagebox.showerror("Server Error!", errormsg)
        else:
            self['bg'] = self.defaultBorderCll