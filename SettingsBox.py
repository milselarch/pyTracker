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

        self.serverEntry = dk.Entry(
            self.innerWrapper, font=self.font, bd=3,
            background='white', relief='flat',
            fg='grey32', selectbackground='grey72',
            highlightcolor='#417aeb', highlightthickness=2,
            width=26, textvariable=self.serverVar
        )
        self.serverEntry.grid(row=100, column=200, pady=(2, 0))

        self.usernameEntry = dk.Entry(
            self.innerWrapper, font=self.font, bd=3,
            background='white', relief='flat',
            fg='grey32', selectbackground='grey72',
            highlightcolor='#417aeb', highlightthickness=2,
            width=26, textvariable=self.usernameVar
        )
        self.usernameEntry.grid(row=150, column=200, pady=(2, 0))

        self.passwordEntry = dk.Entry(
            self.innerWrapper, font=self.font, bd=3,
            background='white', relief='flat',
            fg='grey32', selectbackground='grey72',
            highlightcolor='#417aeb', highlightthickness=2,
            show="*", width=26, textvariable=self.passwordVar
        )
        self.passwordEntry.grid(row=200, column=200, pady=(2, 0))

        self.connectBttn = dk.Button(
            self.innerWrapper, font=self.bttnFont, text='Connect',
            bg='grey42', hoverBg='#1b9eea', pressBg='#417aeb',
            hoverFg='white', pressFg='white', fg='grey99',
            highlightcolor='white', onRelease=self.onConnectPress
        )
        print('CONNECTBTTN', self.connectBttn.fg)
        self.connectBttn.grid(
            row=300, column=200, pady=(2, 0),
            ipady=(2, 3), sticky='ew'
        )

        """
        self.potato = dk.Button(
            self.innerWrapper, font=self.bttnFont, text='Connect',
            bg='grey42', hoverBg='#1b9eea', pressBg='#417aeb',
            hoverFg='pink', pressFg='#417aeb', fg='grey99',
            highlightcolor='white'
        )
        self.potato.grid(
            row=400, column=200, pady=(2, 0),
            ipady=(2, 3), sticky='ew'
        )
        """

        self.defaultBorderCll = 'grey32'
        self.errorBorderCll = '#f44034'
        self['bg'] = self.defaultBorderCll

        self.validate()
        self.grid(padx=5, pady=5)

    @property
    def connected(self):
        if self.history is None:
            return False

        return self.history.isAuthenticated()

    def setConnectedState(self):
        self.serverEntry.config(state='disabled')
        self.usernameEntry.config(state='disabled')
        self.passwordEntry.config(state='disabled')

        self.connectBttn.config(
            text='Disconnect', font=self.bttnFont,
            hoverBg='#ff9b5d', pressBg='#f44034'
        )
        self.validate()

    def logoutFully(self):
        self.setDisconnectedState()
        self.passwordVar.set("")
        self.validate()

    def setDisconnectedState(self):
        self.serverEntry.config(state='normal')
        self.usernameEntry.config(state='normal')
        self.passwordEntry.config(state='normal')
        self.passwordVar.set("")

        self.connectBttn.config(
            text='Connect', font=self.bttnFont,
            hoverBg='#1b9eea', pressBg='#417aeb'
        )

    def loadHistory(self, history):
        self.history = history
        print("LOAD HIST END", history.isAuthenticated())
        self.serverVar.set(history.getServername())
        self.usernameVar.set(history.getUsername())

        if history.isAuthenticated():
            self.passwordVar.set(history.getFakepass())
            self.setConnectedState()
        else:
            self.passwordVar.set("")
            self.setDisconnectedState()

        self.serverEntry.stackReset()
        self.usernameEntry.stackReset()
        self.passwordEntry.stackReset()
        self.validate()

    def validate(self, *args, **kwargs):
        server = self.serverVar.get().strip()
        username = self.usernameVar.get().strip()
        password = self.passwordVar.get()

        #print("VALIDATE", self.history, self.history is None)

        if self.history is None:
            print("HISTORY OFF", self.history)
            self.passwordEntry.config(state='normal')
            self.connectBttn.config(state='disabled')

        elif not self.history.isAuthenticated():
            # print("HISTORY UNAUTHENTICATED")
            self.passwordEntry.config(state='normal')
            # self.passwordVar.set('')

            if server == "" or username == "" or password == "":
                self.connectBttn.config(state='disabled')
            else:
                self.connectBttn.config(state='normal')

        else:
            # hist is authenticated
            # print("VALIDATE OFF")
            self.passwordVar.set(self.history.getFakepass())
            self.passwordEntry.config(state='disabled')
            self.usernameEntry.config(state='disabled')
            self.serverEntry.config(state='disabled')
            self.connectBttn.config(
                state='normal', text='Disconnect'
            )

    def onConnectPress(self, *args):
        if self.connectBttn.isDisabled():
            return

        server = self.serverEntry.get()
        username = self.usernameEntry.get()
        password = self.passwordEntry.get()

        if not self.connected:
            print("CONP", self.connected, server, username, password)
            self.pyTracker.putRequest({
                'cmd': Q_TYPES.LOGIN, 'callback': self.afterConnect,
                'username': username, 'password': password,
                'server': server
            }, False)

        elif not self.history.isBusy():
            self.pyTracker.putRequest({
                'cmd': Q_TYPES.LOGOUT_TEMP,
                'callback': self.afterDisconnect
            }, False)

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
            print("SET CONNECT STATE")
            self.setConnectedState()
            self['bg'] = self.defaultBorderCll

    def afterDisconnect(self, response):
        self.setDisconnectedState()
