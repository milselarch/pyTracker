import threading
import traceback
import time
import sys

import importlib
History = importlib.__import__('History')
CmdTypes = importlib.__import__('CmdTypes')
Q_TYPES = CmdTypes.CmdTypes


class ThreadedHist(threading.Thread):
    def __init__(self, reader, writer):
        threading.Thread.__init__(self)
        self.history = History.History()
        self.inputQueue = writer
        self.outputQueue = reader
        self.processing = False

    def __len__(self):
        return len(self.history)

    def __getitem__(self, item):
        if type(item) == int:
            return self.history.days[item]
        elif type(item) == str:
            return self.history.mapping[item]

    def getServername(self):
        server = self.history.server
        server = '' if server is None else server
        return server

    def getUsername(self):
        username = self.history.username
        username = '' if username is None else username
        return username

    def getFakepass(self):
        return '-' * self.history.passlength

    def isDatabaseLoaded(self):
        return self.history.isDatabaseLoaded()

    def index(self, day):
        return self.history.index(day)

    def filename(self):
        print("LASTFILENA<E", self.history.lastFilename)
        return self.history.lastFilename

    def getLoadType(self):
        return self.history.loadType

    def isAuthenticated(self):
        return self.history.isAuthenticated()

    def logout(self):
        self.history.logoutLocal()

    def handleRequest(self, request, response):
        # print("REQUEST", request)
        cmd = request['cmd']
        payload = None
        error = False

        if cmd == Q_TYPES.READ_DB:
            filename = request['filename']
            response['filename'] = filename

            try:
                self.history.readDatabase(filename)
                payload = True
            except FileNotFoundError:
                payload = FileNotFoundError
                error = FileNotFoundError

        elif cmd == Q_TYPES.READ_TXT:
            filename = request['filename']
            response['filename'] = filename

            try:
                self.history.read(filename)
                payload = True
            except FileNotFoundError:
                payload = FileNotFoundError

        elif cmd == Q_TYPES.READ:
            try:
                filename = self.filename()

                if filename.endswith('.txt'):
                    self.history.read()
                elif filename.endswith('.db'):
                    self.history.readDatabase()
                else:
                    payload = FileExistsError

            except FileNotFoundError:
                payload = FileNotFoundError
            except Exception as e:
                traceback.print_exc(file=sys.stdout)

        elif cmd == Q_TYPES.SWAP_SLOTS:
            slot1 = request['slot1']
            slot2 = request['slot2']
            self.history.slotSwapOrder(slot1, slot2)

        elif cmd == Q_TYPES.EDIT_SLOT:
            slot = request['slot']
            self.history.slotEdit(slot)

        elif cmd == Q_TYPES.CREATE_SLOT:
            day = request['day']
            epochDays = day.getEpochDays()

            if 'stamp' not in request:
                request['stamp'] = None
            if 'ordering' not in request:
                request['ordering'] = None

            slot = self.history.slotMake(
                epochDays=epochDays, title=request['title'],
                duration=request['duration'],
                surplus=request['surplus'],
                saved=request['saved'], parentDay=day,
                stamp=request['stamp'],
                ordering=request['ordering']
            )

            payload = slot

        elif cmd == Q_TYPES.DELETE_SLOT:
            slot = request['slot']
            # print("DELETE SKOIT", slot)
            self.history.slotDelete(slot)

        elif cmd == Q_TYPES.UPDATE_TRANSACTIONS:
            # print("TRANS-COVERTING")
            try:
                self.history.coverTransactions()
            except Exception as e:
                error = e

        elif cmd == Q_TYPES.LOGIN:
            payload = self.history.remoteLogin(
                server=request['server'], username=request['username'],
                password=request['password']
            )

        elif cmd == Q_TYPES.LOGOUT:
            self.history.logoutFully()

        elif cmd == Q_TYPES.LOGOUT_TEMP:
            self.history.logoutLocal()

        elif cmd == Q_TYPES.SERVER_PING:
            payload = self.history.serverPing()

        elif cmd == Q_TYPES.DAY_EDIT:
            day = request['day']
            try:
                if day.getIsFake():
                    payload = self.history.dayMake(day)
                else:
                    payload = self.history.dayEdit(day)
            except Exception as e:
                traceback.print_exc(file=sys.stdout)

        elif cmd == Q_TYPES.EXPORT_TXT_FILE:
            fileobj = request['fileobj']
            self.history.exportFile(fileobj)

        else:
            error = True

        response['error'] = error
        response['payload'] = payload
        return response

    def run(self):
        while True:
            time.sleep(0.1)
            # print("WAITPTATTO")
            if self.inputQueue.empty():
                time.sleep(0.1)
                continue

            self.processing = True
            request = self.inputQueue.get()
            cmd = request['cmd']
            response = {'cmd': cmd, 'request': request}

            try:
                self.handleRequest(request, response)
            except Exception as e:
                traceback.print_tb(e.__traceback__)
                response['error'] = e
            finally:
                self.outputQueue.put(response)
                self.processing = False

    def isBusy(self):
        return self.processing or not self.inputQueue.empty()


