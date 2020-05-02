import CmdTypes

QTYPES = CmdTypes.CmdTypes


class HistBar(object):
    dayWidth = 5

    def __init__(
        self, grapher, days, day
    ):
        self.maxPropagations = 100
        self.grapher = grapher
        self.canvas = grapher.canvas
        self.days = days

        self.day = day
        self.day.addCallback(self.onDayEdit)
        self.identifier = None
        self.makeDayIdentifier()

        self.factor = grapher.factor

        self.cHours = None
        self.cTotal = None
        self.prevHistBar = None
        self.nextHistBar = None

        self.needsRefresh = False

        self.baseLine = grapher.baseLine
        self.dateLblHeight = grapher.dateLblHeight
        self.hourHeight = grapher.hourHeight
        self.dateLblBuffer = grapher.dateLblBuffer
        self.dateLblSep = grapher.dateLblSep
        self.zeroHeight = grapher.zeroHeight

    def setNext(self, histbar):
        self.nextHistBar = histbar

    def setPrev(self, histbar):
        self.prevHistBar = histbar

    def onDayEdit(self, day, slot=None, cmd=None):
        # print('EDIT-HISTB', day, slot, cmd)
        assert self.day is day
        defer = self.grapher.deferRender
        defer |= cmd == QTYPES.DEFERRED_RENDER_DAY

        if defer:
            self.needsRefresh = True
        else:
            self.refresh(True)

    def refresh(self, resetCarries=False):
        self.wipeRenders()
        if resetCarries:
            self.resetAllCarries()

        self.render()
        self.grapher.raiseQuotaLines()
        self.needsRefresh = False

    def resetCarries(self):
        self.cHours = None

    def resetAllCarries(self):
        propagations = 0
        histbar = self

        while histbar is not None:
            histbar.resetCarries()
            histbar.refresh()
            histbar = histbar.nextHistBar
            propagations += 1

            if propagations > self.maxPropagations:
                break

    def wrap(self, *tags):
        # print(tags)
        if len(tags) == 1 and type(tags[0]) in (list, tuple):
            tags = tags[0]
            
        return (self.identifier,) + tags

    def makeDayLabel(self, day, pastX):
        # print('INDEX DAY',days.index(day),k,date)
        dayWidth = 2 * (self.dayWidth // 2) + 1
        monthText = f"{day.dateobj.month}-{day.dateobj.year}"
        hours = day.getHours()

        # print('INDEX DAY',index,k,date)
        barLength = self.dateLblHeight * self.hourHeight
        lineBottom = self.baseLine - barLength
        lineDist = max(hours * self.hourHeight, self.dateLblBuffer)
        lineTop = self.baseLine - self.dateLblSep - lineDist

        self.canvas.create_text((
            pastX + (0.5 * dayWidth) // 1,
            lineBottom - self.dateLblBuffer
        ),
            text=monthText, fill='grey32',
            font=('Anson', 15), tags=self.wrap('date label'),
            anchor='s'
        )

        fill = 'grey82'
        if lineBottom > lineTop:
            lineDist = self.dateLblBuffer
            lineTop = self.baseLine - self.dateLblSep - lineDist
            lineBottom = lineTop
            fill = ""

        self.canvas.create_line((
            pastX + (0.5 * dayWidth) // 1,
            lineBottom,
            pastX + (0.5 * dayWidth) // 1,
            lineTop
        ),
            fill=fill, tags=self.wrap('date label')
        )

    def getDebtCoords(self):
        dd = 2 * (self.dayWidth // 2) + 1
        # REMOVE_IM
        scaleFactor = self.baseLine / max(self.grapher.maxDebt, 1)
        pastX = self.getPastX()

        return [
            pastX + dd,
            self.baseLine - self.day.getDebt() * scaleFactor +
            self.grapher.botSep / 2
        ]

    def drawDebtLines(self):
        assert self.prevHistBar is not None
        currentDebtCoords = self.getDebtCoords()
        previousDebtCoords = self.prevHistBar.getDebtCoords()
        assert currentDebtCoords != previousDebtCoords
        coords = previousDebtCoords + currentDebtCoords

        # print(debtCoords[::2]
        self.canvas.create_line(
            coords,
            fill='grey32',
            # self.getColour((maxDebt-abs(day.getDebt()))/20),
            width=3,
            # joinstyle='round',
            # smooth=True,
            stipple='gray25',
            tags=self.wrap('debt_line',)
        )
        self.canvas.create_line(
            coords,
            fill='grey32',
            # self.getColour((maxDebt-abs(day.getDebt()))/20),
            width=3,
            # joinstyle='round',
            # smooth=True,
            stipple='gray75',
            tags=self.wrap('debt_line2',)
        )

        # self.canvas.tag_lower('white_gap')
        self.canvas.tag_lower('debt_line2')

    def wipeRenders(self):
        assert self.identifier is not None
        self.canvas.delete(self.identifier)

    def getPastX(self):
        dayIndex = self.days.index(self.day)
        dayWidth = self.grapher.dayWidth
        pastX = self.grapher.leftOffset + dayIndex * dayWidth
        return pastX

    def render(self, pastX=None):
        if pastX is None:
            pastX = self.getPastX()

        if self.day.dateobj.day == 1:
            dayWidth = 2 * (self.dayWidth // 2) + 1
            self.makeDayLabel(self.day, pastX)

        self.drawNormalSlots(self.day, pastX, self.dayWidth)
        self.drawCummulative(pastX)

        if self.prevHistBar is not None:
            self.drawDebtLines()

    def getCTotal(self):
        if self.cTotal is None:
            if self.prevHistBar is not None:
                histbar, propagateHists = self.prevHistBar, []

                while histbar.cTotal is None:
                    # collect all histbars with unfilled cHours
                    propagateHists.append(histbar)
                    histbar = histbar.prevHistBar
                for histbar in reversed(propagateHists):
                    # propagate the filling of all cHour
                    histbar.getCTotal()

                assert self.prevHistBar.cTotal is not None
                prevCTotal = self.prevHistBar.getCTotal()
                hoursToday = self.day.getHours()
                self.cTotal = prevCTotal * self.factor + 1
                # input(f"INDEX {index} {self.cTotal}")

            elif self.day.getValid() is not None:
                # this is the first day and is valid
                self.cTotal = 1
            else:
                # this is the first day
                self.cTotal = 0

        assert self.cTotal is not None
        return self.cTotal

    def getCHours(self):
        # print('CHOURS NOW', self.cHours, self.day.date)
        if self.cHours is None:
            if self.prevHistBar is not None:
                histbar, propagateHists = self.prevHistBar, []

                while histbar.cHours is None:
                    # collect all histbars with unfilled cHours
                    propagateHists.append(histbar)
                    histbar = histbar.prevHistBar
                for histbar in reversed(propagateHists):
                    # propagate the filling of all cHour
                    histbar.getCHours()

                assert self.prevHistBar.cHours is not None
                prevCHours = self.prevHistBar.getCHours()
                self.cHours = (
                    self.factor * prevCHours +
                    self.day.getHours()
                )

            elif self.day.getValid() is not None:
                # this is the first day and is valid
                self.cHours = self.day.getHours()
            else:
                # this is the first day
                self.cHours = 0

        assert self.cHours is not None
        return self.cHours

    def drawCummulative(self, pastX):
        cLength = self.getCHours() / self.getCTotal()
        cFill = self.grapher.getColour(cLength)
        dayWidth = 2 * (self.dayWidth // 2) + 1

        self.canvas.create_rectangle(
            pastX,
            self.baseLine + self.grapher.botSep,
            pastX + dayWidth,
            self.baseLine + self.grapher.cHourHeight * cLength +
            self.grapher.botSep,
            tags=self.wrap(),
            fill=cFill,
            width=0
            )

    def makeDayTag(self, date):
        return f'date:{date}'

    def makeDayIdentifier(self):
        self.identifier = f'DAY-{self.day.date}'
        return self.identifier

    def drawNormalSlots(self, day, pastX, dayWidth):
        # print(pastX,dayWidth)
        hours = day.getHours()
        socialised = day.getSocialisedHours()
        # print("HOURS", hours)
        # hours -= walks

        if day.getValid():
            fill = '#417aeb'
        else:
            # print("INVALID")
            fill = '#e84444'  # '#f65050'

        zeroHeight = 0
        height = hours * self.hourHeight
        # when hours/hourHeight == 0
        if self.zeroHeight < 1:
            zeroHeight = self.zeroHeight * self.hourHeight

        height = max(height, zeroHeight)
        dateTag = self.makeDayTag(day.date)

        rect = self.canvas.create_rectangle(
            pastX, self.baseLine, pastX + dayWidth,
            self.baseLine - height, fill=fill, width=0,
            tags=self.wrap(dateTag, 'normal')
        )

        # self.canvas.tag_bind(rect, '<ButtonPress-1>', self.onCnvEnter)

        if socialised != 0:
            if day.getValid():
                wfill = '#95b3ef'  # '#6699FF'
            else:
                wfill = '#f48686'  # '#ff5050'

            endY = self.baseLine - hours * self.hourHeight
            startY = endY - socialised * self.hourHeight

            lightrect = self.canvas.create_rectangle(
                pastX, startY, pastX + dayWidth, endY,
                fill=wfill, width=0,
                tags=self.wrap(dateTag, 'socialised')
            )

            """
            self.canvas.tag_bind(
                lightrect, '<ButtonPress-1>', self.onCnvEnter
                )
            """

        # print(dateTag)