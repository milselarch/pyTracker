import sys
from PyQt5.QtWidgets import QWidget, QApplication
from PyQt5.QtGui import QPainter, QColor, QBrush

import importlib

txtHistory = importlib.__import__('history parser 0-03')

class Grapher(QWidget):
    def __init__(self):
        super().__init__()
        self.width = 1000
        self.height = 450
        self.baseLine = 320
        self.leftOffset = 50
        self.rightOffset = 50
        self.hourHeight = 20
        self.zeroHeight = 0.25
        self.cHourHeight = 10
        self.dayWidth = 4
        self.botSep = 5
        self.scrollWidth = 0
        self.dateLblSep = 6
        self.dateLblHeight = 12
        self.dateLblBuffer = 5

        self.onMasterHover = lambda *args:None
        self.onMasterClick = lambda *args:None

        self.factor = 0.88
        self.cTotal = 1
        self.days = None

        self.begin = 0
        self.mid = self.width/2
        self.end = self.width
        self.scrollState = 'end'
        #self['bg'] = 'white'

        self.on = False
        self.initUI()
        self.show()
        
    def initUI(self):      
        self.setGeometry(300, 300, 350, 100)
        self.setWindowTitle('Colours')

    def paintEvent(self, e):
        if self.on:
            #print('potato')
            qp = QPainter()
            qp.begin(self)
            self.drawRectangles(qp)
            qp.end()

        self.on = not self.on
        
    def drawRectangles(self, qp):
        col = QColor(0, 0, 0)
        col.setNamedColor('#d4d4d4')
        qp.setPen(col)

        qp.setBrush(QColor(200, 0, 0))
        qp.drawRect(10, 15, 90, 60)

        qp.setBrush(QColor(255, 80, 0, 160))
        qp.drawRect(130, 15, 90, 60)

        qp.setBrush(QColor(25, 0, 90, 200))
        qp.drawRect(250, 15, 90, 60)
        
if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = Grapher()
    sys.exit(app.exec_())
