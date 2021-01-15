from tkinter import *

import traceback
import importlib

dk = importlib.__import__('dkinter')


class ErrorWindow(Toplevel):
    def __init__(self, master, error, pyTracker=None):
        Toplevel.__init__(self, master)
        if pyTracker is None:
            pyTracker = master

        self.pyTracker = pyTracker
        self.text_wid = None
        self.error = error
        self.make()

        self.master.grid(row=100, column=100)

    def make(self):
        self.text_wid = Text(self)
        self.text_wid.grid(row=100, column=100)

        error_message = ''.join(traceback.format_exception(
            etype=type(self.error), value=self.error,
            tb=self.error.__traceback__
        ))

        self.text_wid.insert(
            INSERT, error_message
        )

