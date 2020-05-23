import threading
import traceback
import mTypes
import config
import time
import sys

import importlib
History = importlib.__import__('History')
CmdTypes = importlib.__import__('CmdTypes')
Q_TYPES = CmdTypes.CmdTypes


class ThreadedHist(threading.Thread):
    def __init__(self, reader, writer, conf, allowUnsafe=False):
        threading.Thread.__init__(self)
        conf = config.config() if conf is None else conf
        self.conf = conf
        self.history = History.History(
            conf=conf, allow_unsafe=allowUnsafe
        )

        self.inputQueue = writer
        self.outputQueue = reader

        self.callbacking = mTypes.Boolean(False)
        self.processing = False

    @property
    def days(self):
        return self.history.days

    def __len__(self):
        return len(self.history)

    def __enter__(self, *args):
        assert not self.callbacking
        self.callbacking = True

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.callbacking = False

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

    def getOrderingBefore(self, ordering):
        return self.history.getOrderingBefore(ordering)

    def getOrderingAfter(self, ordering):
        return self.history.getOrderingAfter(ordering)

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

    def isBusy(self):
        if not self.inputQueue.empty():
            return True
        elif not self.outputQueue.empty():
            return True
        elif self.callbacking:
            return True
        elif self.processing:
            return True

        return False

    def makeDatabase(self, filename):
        outHist = History.History(fake_time=True)
        outHist.openDatabase(filename, makeTables=True)
        outHist.commit()

    def handleRequest(self, request):
        # print("REQUEST", request)
        cmd = request['cmd']
        payload = None

        if cmd == Q_TYPES.READ_DB:
            filename = request['filename']
            self.history.readDatabase(filename)
            payload = filename

        elif cmd == Q_TYPES.READ_TXT:
            filename = request['filename']
            self.history.read(filename)
            payload = filename

        elif cmd == Q_TYPES.READ:
            filename = self.filename()

            if filename.endswith('.txt'):
                self.history.read()
            elif filename.endswith('.db'):
                self.history.readDatabase()
            else:
                raise FileExistsError

        elif cmd == Q_TYPES.SWAP_SLOTS:
            slot1 = request['slot1']
            slot2 = request['slot2']
            self.history.slotSwapOrder(slot1, slot2)

        elif cmd == Q_TYPES.SAVE_THEN_SWAP:
            slot1 = request['slot1']
            slot2 = request['slot2']
            self.history.saveThenSwap(slot1, slot2)

        elif cmd == Q_TYPES.EDIT_SLOT:
            slot = request['slot']
            self.history.slotEdit(slot)

        elif cmd == Q_TYPES.SAVE_SLOT:
            slot = request['slot']
            self.history.slotMake(slot)

        elif cmd == Q_TYPES.MAKE_SLOT:
            day = request['day']
            epochDays = day.getEpochDays()

            if 'stamp' not in request:
                request['stamp'] = None
            if 'ordering' not in request:
                request['ordering'] = None
            if 'trace' not in request:
                request['trace'] = False

            slot = self.history.slotRawMake(
                epochDays=epochDays, title=request['title'],
                duration=request['duration'],
                surplus=request['surplus'],
                saved=request['saved'], parentDay=day,
                stamp=request['stamp'],
                ordering=request['ordering'],
                trace=request['trace']
            )

            payload = slot

        elif cmd == Q_TYPES.DELETE_SLOT:
            slot = request['slot']
            # print("DELETE SKOIT", slot)
            self.history.slotDelete(slot)

        elif cmd == Q_TYPES.UPDATE_TRANSACTIONS:
            # print("TRANS-COVERTING")
            self.history.coverTransactions()

        elif cmd == Q_TYPES.LOGIN:
            print('THH-LOGIN-REMOTE')
            payload = self.history.remoteLogin(
                server=request['server'], username=request['username'],
                password=request['password']
            )

        elif cmd == Q_TYPES.LOGOUT:
            self.history.logoutFully()

        elif cmd == Q_TYPES.LOGOUT_TEMP:
            self.history.logoutLocal()

        elif cmd == Q_TYPES.SERVER_PING_OR_UPDATE:
            # lastSyncID, lastSyncHash = self.getLastSyncedTx()
            payload = self.history.serverUpdate()

        elif cmd == Q_TYPES.DAY_EDIT:
            day = request['day']

            try:
                payload = self.history.dayEdit(day)
            except Exception as e:
                traceback.print_exc(file=sys.stdout)

        elif cmd == Q_TYPES.EXPORT_TXT_FILE:
            fileobj = request['fileobj']
            self.history.exportFile(fileobj)

        elif cmd == Q_TYPES.EXPORT_DB_FILE:
            fileobj = request['fileobj']
            self.history.exportDbFile(fileobj)

        elif cmd == Q_TYPES.RESYNC_ALL:
            payload = self.history.resyncAll()

        else:
            raise NotImplementedError

        return payload

    def safeHandleRequest(self, request, response):
        try:
            payload = self.handleRequest(request)
            response['payload'] = payload
            response['error'] = False
        except Exception as e:
            tb = traceback.format_exc()
            response['traceback'] = tb
            response['error'] = e
            print(tb)

        return response

    def run(self):
        while True:
            time.sleep(0.1)

            if self.inputQueue.empty():
                time.sleep(0.1)
                continue

            self.processing = True
            request = self.inputQueue.get()
            cmd = request['cmd']

            response = {'cmd': cmd, 'request': request}
            self.safeHandleRequest(request, response)
            self.outputQueue.put(response)
            self.processing = False

