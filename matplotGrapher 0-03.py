import sys
import random
import matplotlib
import numpy as np
import functools

matplotlib.use("Qt5Agg")
from PyQt5 import QtCore
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QMenu, QVBoxLayout,
    QHBoxLayout, QSizePolicy, QMessageBox, QWidget,
    QScrollArea
    )
from numpy import arange, sin, pi
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

import importlib
txtHistory = importlib.__import__('history parser 0-03')

class MyMplCanvas(FigureCanvas):
    """Ultimately, this is a QWidget (as well as a FigureCanvasAgg, etc.)."""
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        #self.fig.tight_layout()
        #one row, one column, first plot
        self.axes = self.fig.add_subplot(1,1,1,axisbg='r')
        # We want the axes cleared every time plot() is called
        self.axes.hold(False)
        self.axes.margins(x=0, y=0)

        # set graph to fill entire figure
        # left/right/bottom/top is fraction of total (max 1)
        self.fig.subplots_adjust(left=0,right=1,bottom=0,top=1)

        self.compute_initial_figure()
        #print(help(self.fig.tight_layout))
        #print(dir(self.fig), '\n', dir(self.axes))

        #help(FigureCanvas.layout)
        FigureCanvas.__init__(self, self.fig)
        self.setParent(parent)

        FigureCanvas.setSizePolicy(self,
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
            )
        FigureCanvas.updateGeometry(self)

    def compute_initial_figure(self):
        pass

class MyStaticMplCanvas(MyMplCanvas):
    """Simple canvas with a sine plot."""
    def compute_initial_figure(self):
        self.txtHistory = txtHistory.history()
        self.txtHistory.read()

        print(self.txtHistory)

        #print(list(self.txtHistory[k]['hours'] for k in range(100)))
        data = functools.reduce(
            lambda x,y: x+y,
            list((k,)*int(self.txtHistory[k]['hours']) for
            k in range(len(self.txtHistory))
            ))
        
        self.axes.margins(x=0, y=0)
        print(dir(self.fig))
        self.axes.hist(
            data
            ,bins=np.arange(min(data), 50, 1)
            ,lw=0
            )
        self.axes.axis('off')

        #help(self.axes)
        #self.subplot_adjust(left=0.1, right=0.9, top=0.9, bottom=0.1)
        

class ApplicationWindow(QMainWindow):
    def __init__(self):
        QMainWindow.__init__(self)
        self.setAttribute(QtCore.Qt.WA_DeleteOnClose)
        self.setWindowTitle("application main window")

        self.file_menu = QMenu('&File', self)
        self.file_menu.addAction('&Quit', self.fileQuit,
            QtCore.Qt.CTRL + QtCore.Qt.Key_Q
            )
        self.menuBar().addMenu(self.file_menu)

        self.help_menu = QMenu('&Help', self)
        self.menuBar().addSeparator()
        self.menuBar().addMenu(self.help_menu)

        self.help_menu.addAction('&About', self.about)

        #listBox = QVBoxLayout(self)
        scroll = QScrollArea(self)
        #listBox.addWidget(scroll)

        self.main_widget = QWidget(scroll)
        l = QHBoxLayout(self.main_widget)
        sc = MyStaticMplCanvas(self.main_widget, width=5, height=2)
        l.addWidget(sc)

        self.main_widget.setFocus()
        #self.setCentralWidget(self.main_widget)
        self.setCentralWidget(scroll)

        self.statusBar().showMessage("All hail matplotlib!", 2000)

    def fileQuit(self):
        self.close()

    def closeEvent(self, ce):
        self.fileQuit()

    def about(self):
        QMessageBox.about(self, "About",
  """embedding_in_qt5.py example
  Copyright 2015 BoxControL

  This program is a simple example of a Qt5 application embedding matplotlib
  canvases. It is base on example from matplolib documentation, and initially was
  developed from Florent Rougon and Darren Dale.

  http://matplotlib.org/examples/user_interfaces/embedding_in_qt4.html

  It may be used and modified with no restriction; raw copies as well as
  modified versions may be distributed without limitation."""
  )

if __name__ == '__main__':
    app = QApplication(sys.argv)

    aw = ApplicationWindow()
    aw.setWindowTitle("PyQt5 Matplot Example")
    aw.show()
    #sys.exit(qApp.exec_())
    app.exec_()

