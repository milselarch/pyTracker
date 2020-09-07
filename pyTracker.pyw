from tkinter import *
from tkinter import ttk
from tkinter import filedialog
from tkinter import messagebox

import tkinter.messagebox

import version
import datetime
import argparse
import CmdTypes
import queue
import time
import copy

import config
import sys

import importlib
dk = importlib.__import__('dkinter')
grapher = importlib.__import__('grapher')
InfoBox = importlib.__import__('InfoBox')
MenuBar = importlib.__import__('menubar')
LoadingIcon = importlib.__import__('LoadingIcon')
ThreadHist = importlib.__import__('ThreadedHist')
QTYPES = CmdTypes.CmdTypes

Datetime = datetime.datetime


class DataApp(dk.PlusFrame):
    def __init__(self, master, configFile=None, allowUnsafe=False):
        dk.PlusFrame.__init__(self, master, bindScroll=True)
        self.configData = config.config(configFile)

        self['bg'] = 'white'
        self.lastLoadDate = None

        self.readQueue = queue.Queue()
        self.writeQueue = queue.Queue()
        self.threadHist = ThreadHist.ThreadedHist(
            reader=self.readQueue, writer=self.writeQueue,
            conf=self.configData, allowUnsafe=allowUnsafe
        )

        self.onScroll = self.onMouseWheel
        self.loading = False
        self.hidden = False
        self.graphHeight = 500
        
        self.make()
        self.openFile()
        self.setMain()
        self.grid()
        self.threadHist.start()

    def setMain(self):
        self.topline = Frame(self, height=2, bg='grey96')
        self.topline.grid(
            row=0, column=100, columnspan=1000, sticky='ew'
            )
        
        self.graph.onMasterHover = self.onCnvEnter
        self.graph.onMasterClick = self.onCnvPress

        self.master.rowconfigure(0, weight=1)
        self.master.columnconfigure(0, weight=1)
        self.grid(row=0, column=0, sticky='nsew')

        self.update()
        self.master.minsize(1000, self.winfo_height())
        self.pollQueue()
        self.pollReload()

        try:
            self.master.state('zoomed')
        except TclError:
            self.master.attributes('-zoomed', True)

    def make(self):
        self.menuFrame = MenuBar.Menubar(
            self, onOpen=self.openFile, onDefault=self.onDefault,
            onExport=self.onExport, onCreate=self.initDb,
            onExportDb=self.onExportDb
        )
        self.menuFrame.grid(row=1, column=100, sticky='ew')

        #self.columnconfigure(110, weight=1)

        self.topPad = Frame(self,bg='white')
        self.topPad.grid(row=90,column=100,sticky='nsew')
        self.botPad = Frame(self,bg='white')
        self.botPad.grid(row=110,column=100,sticky='nsew')
        self.rowconfigure(110, weight=1)
        self.rowconfigure(90, weight=1)
        
        self.graph = grapher.HistGraph(self)
        self.graph.height = self.graphHeight
        self.graph.grid(
            row=100, column=100, sticky='nsew', pady=(0, 12)
        )

        #self.rowconfigure(100, weight=1)
        self.columnconfigure(100, weight=1)
        
        self.hScrolly = ttk.Scrollbar(self,orient='horizontal')
        self.hScrolly.grid(row=200,column=100,sticky='ew')
        self.graph.setScrollBar(self.hScrolly)
        self.vScrolly = ttk.Scrollbar(self,orient='vertical')
        #self.vScrolly.grid(row=100,column=200,sticky='ns')

        self.midline = Frame(self, width=2, bg='grey96')
        self.midline.grid(
            row=0, column=200, rowspan=1000, sticky='ns'
            )
        
        self.infoBox = InfoBox.InfoBox(
            self, cmdWriter=self.putRequest,
            conf=self.configData, hist=self.threadHist
        )

        self.infoBox.grid(
            row=0, column=300, sticky='ns',
            rowspan=300
        )

        self.loadIcon = LoadingIcon.LoadingIcon(self)
        self.menuFrame.load(self.loadIcon)
        self.menuFrame.load(self.graph.loadIcons(self))
        self.menuFrame.load(self.infoBox.loadIcons(self))

        self.master.columnconfigure(300, weight=0)
        self.master.rowconfigure(100, weight=0)

    def pollReload(self):
        pass

    def initDb(self, filename):
        self.threadHist.makeDatabase(filename)

    def onDefault(self):
        filename = filedialog.askopenfilename(
            parent=self, initialdir='',
            filetypes=[
                ("Text files", "*.txt"), ("database files", "*.db")
            ]
        )

        print(f"FEFF {filename}")
        if filename == ():
            return

        extension = filename[filename.rindex('.'):]
        if extension == '.txt':
            self.configData['text-file'] = filename
        elif extension == '.db':
            self.configData['sqlite-file'] = filename

        self.configData.writeOut()
        self.openFile(filename)

    def onExport(self, fileobj):
        self.putRequest({
            'cmd': QTYPES.EXPORT_TXT_FILE, 'fileobj': fileobj
        })

    def onExportDb(self, fileobj):
        self.putRequest({
            'cmd': QTYPES.EXPORT_DB_FILE, 'fileobj': fileobj
        })

    def isReadQueueEmpty(self):
        return self.readQueue.empty()

    def isWriteQueueEmpty(self):
        return self.writeQueue.empty()

    def putRequest(self, request, autoreject=False):
        if autoreject and self.threadHist.isBusy():
            return False

        # print("PUT REQEUEST", request)
        self.writeQueue.put(request)
        return True

    def pollQueue(self):
        status = self.threadHist.isBusy()
        connected = self.threadHist.isAuthenticated()
        self.loadIcon.set_connected(connected)
        self.loadIcon.set_status(status)

        if self.readQueue.empty():
            return self.after(100, self.pollQueue)

        with self.threadHist:
            response = self.readQueue.get()
            request = response['request']

            if 'callback' in request:
                callback = request['callback']
                callback(response)

        return self.after(20, self.pollQueue)

    def onGraphLoaded(self, data):
        if not (data['error'] is False):
            # print("LOAD ERROR", data)
            messagebox.showerror("Load Error!", data)
            return

        self.loading = True
        cmd = data['cmd']
        print("COMMAND", cmd)
        assert cmd in (QTYPES.READ_DB, QTYPES.READ_TXT, QTYPES.READ)
        filename = data['payload']
        filename = '' if filename is None else filename
        error = data['error']

        if isinstance(error, FileNotFoundError):
            tkinter.messagebox.showerror(
                "File not found!", f"{filename} not found"
            )
        else:
            self.graph.makeSlots(self.threadHist, reset=True)

            if '/' in filename:
                filename = filename[filename.rindex('/') + 1:]

            self.menuFrame.setName(filename)
            self.refreshInfoBox()

        self.loading = False
        self.graph.setNotLoading()
        self.lastLoadDate = Datetime.now()

    def openFile(self, filename=None):
        print('FILE OPEN', filename)
        if filename is None:
            filename = self.configData.getDefaultFile()
            print('DEFAULT FILE', filename)

        cmd = QTYPES.READ_TXT
        if filename == ():
            return

        if type(filename) is not str:
            raise TypeError(f"FILENAME TYPE INVALID {filename}")

        if filename.endswith('.db'):
            print('ENDSWITH .DB')
            cmd = QTYPES.READ_DB

        self.loadGraph(cmd, filename)

    def loadGraph(self, cmd=QTYPES.READ, filename=None):
        self.loading = True
        self.graph.setLoading()
        self.putRequest({
            'cmd': cmd, 'filename': filename,
            'callback': self.onGraphLoaded
        })

    def refreshInfoBox(self):
        self.infoBox.forcePopulate(self.threadHist[-1], lock=True)

    def onCnvEnter(self, day):
        if not self.loading:
            self.infoBox.populate(day)

    def onCnvPress(self, day):
        if not self.loading:
            self.infoBox.populate(day, lock=True)

    @staticmethod
    def isParentOrEqual(parent, widget):
        if str(parent) in str(widget):
            # print('YAS', str(parent).index(str(widget)) == 0)
            return str(widget).index(str(parent)) == 0

        return False

    def onMouseWheel(self, event):
        # event.delta equation is not cross-platform
        wid = event.widget

        if self.isParentOrEqual(self.graph, wid):
            self.graph.onMouseWheel(event)
        elif self.isParentOrEqual(self.infoBox, wid):
            self.infoBox.onMouseWheel(event)

        #print('MALAO')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--config', nargs='?', type=str,
        const=None
    )
    parser.add_argument(
        '--allow-unsafe', action='store_true'
    )

    args = parser.parse_args()

    root = Tk()
    root.title(f'pyTracker v{version.__VERSION__}')
    img = Image("photo", file="icon.png")
    root.tk.call('wm', 'iconphoto', root._w, img)

    root = DataApp(
        root, configFile=args.config,
        allowUnsafe=args.allow_unsafe
    )

    #root.setMain()
    #root.grid()
    
    root.mainloop()
