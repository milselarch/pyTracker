import threading
import time

import importlib
txtHistory = importlib.__import__('history parser')


class ThreadedHist(threading.Thread):
    def __init__(self, queue):
        threading.Thread.__init__(self)
        self.txtHistory = txtHistory.History()
        self.queue = queue

    def run(self):
        time.sleep(5)  # Simulate long running process
        self.queue.put("Task finished")
