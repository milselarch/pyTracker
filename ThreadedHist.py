import threading
import traceback
import time

import importlib
txtHistory = importlib.__import__('history parser')
CmdTypes = importlib.__import__('CmdTypes')
Q_TYPES = CmdTypes.CmdTypes


class ThreadedHist(threading.Thread):
    def __init__(self, reader, writer):
        threading.Thread.__init__(self)
        self.txtHistory = txtHistory.History()
        self.inputQueue = writer
        self.outputQueue = reader

    def __len__(self):
        return len(self.txtHistory)

    def __getitem__(self, item):
        if type(item) == int:
            return self.txtHistory.days[item]

        elif type(item) == str:
            return self.txtHistory.mapping[item]

    def index(self, day):
        return self.txtHistory.index(day)

    def filename(self):
        print("LASTFILENA<E", self.txtHistory.lastFilename)
        return self.txtHistory.lastFilename

    def getLoadType(self):
        return self.txtHistory.loadType

    def handleRequest(self, request, response):
        print("REQUEST", request)
        cmd = request['cmd']
        payload = None
        error = False

        if cmd == Q_TYPES.READ_DB:
            filename = request['filename']
            response['filename'] = filename

            try:
                self.txtHistory.readDatabase(filename)
                payload = True
            except FileNotFoundError:
                payload = FileNotFoundError

        elif cmd == Q_TYPES.READ_TXT:
            filename = request['filename']
            response['filename'] = filename

            try:
                self.txtHistory.read(filename)
                payload = True
            except FileNotFoundError:
                payload = FileNotFoundError

        elif cmd == Q_TYPES.READ:
            try:
                filename = self.filename()

                if filename.endswith('.txt'):
                    self.txtHistory.read()
                elif filename.endswith('.db'):
                    self.txtHistory.readDatabase()
                else:
                    payload = FileExistsError

            except FileNotFoundError:
                payload = FileNotFoundError

        elif cmd == Q_TYPES.SWAP_SLOTS:
            ordering1 = request['ordering1']
            ordering2 = request['ordering2']
            self.txtHistory.swapOrder(ordering1, ordering2)

        elif cmd == Q_TYPES.EDIT_SLOT:
            name = request['name']
            duration = request['duration']
            surplus = request['surplus']
            ID = request['ID']
            self.txtHistory.slotEdit(
                ID, name, duration, surplus
            )

        elif cmd == Q_TYPES.CREATE_SLOT:
            day = request['day']
            epochDays = day.getEpochDays()
            stamp = request['stamp']
            ordering = request['ordering']
            title = request['title']
            duration = request['duration']
            surplus = request['surplus']
            saved = request['saved']
            ID = self.txtHistory.slotMake(
                epochDays, stamp, ordering, title,
                duration, surplus, saved
            )

            payload = ID

        elif cmd == Q_TYPES.DELETE_SLOT:
            ID = request['ID']
            self.txtHistory.slotDelete(ID)

        elif cmd == Q_TYPES.EDIT_SLOT:
            ID = request['ID']
            name = request['name']
            duration = request['duration']
            surplus = request['surplus']
            self.txtHistory.slotEdit(
                ID, name, duration, surplus
            )

        elif cmd == Q_TYPES.UPDATE_TRANSACTIONS:
            print("TRANS-COVERTING")
            self.txtHistory.coverTransactions()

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




