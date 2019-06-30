class HistBar(object):
    dayWidth = 5

    def __init__(
        self, grapher, days, day
    ):
        self.grapher = grapher
        self.canvas = grapher.canvas
        self.days = days
        self.day = day

        self.baseLine = grapher.baseLine
        self.dateLblHeight = grapher.dateLblHeight
        self.hourHeight = grapher.hourHeight
        self.dateLblBuffer = grapher.dateLblBuffer
        self.dateLblSep = grapher.dateLblSep
        self.zeroHeight = grapher.zeroHeight

    def makeDayLabel(self, day, pastX):
        # day = copy.deepcopy(dayData)
        date = day.date
        # print('INDEX DAY',days.index(day),k,date)
        dayWidth = 2 * (self.dayWidth // 2) + 1
        monthYear = date[date.index('-') + 1:]
        index = self.days.index(day)
        hours = day.getHours()

        # print('INDEX DAY',index,k,date)
        barTop = self.baseLine - self.dateLblHeight * self.hourHeight

        self.canvas.create_text((
            pastX + (0.5 * dayWidth) // 1,
            barTop - self.dateLblBuffer
        ),
            text=monthYear, fill='grey32',
            font=('Anson', 15), tags=('date label',),
            anchor='s'
        )
        self.canvas.create_line((
            pastX + (0.5 * dayWidth) // 1,
            barTop,
            pastX + (0.5 * dayWidth) // 1,
            self.baseLine - self.dateLblSep -
            max(hours * self.hourHeight, self.dateLblBuffer)
        ),
            fill='grey82', tags=('date label',)
        )

    def render(self, pastX=None):
        if pastX is None:
            dayIndex = self.days.index(self.day)
            dayWidth = self.grapher.dayWidth
            pastX = self.grapher.leftOffset + dayIndex * dayWidth

        date = self.day.date
        monthYear = date[date.index('-') + 1:]

        if date[:2] == '1-':
            dayWidth = 2 * (self.dayWidth // 2) + 1
            self.makeDayLabel(self.day, pastX)

        self.drawNormalSlots(self.day, pastX, self.dayWidth)

    def makeDayTag(self, date):
        return f'date:{date}'

    def drawNormalSlots(self, day, pastX, dayWidth):
        # print(pastX,dayWidth)
        hours = day.getHours()
        socialised = day.getSocialisedHours()
        # print("HOURS", hours)
        # hours -= walks

        if day.getValid() == True:
            fill = '#417aeb'
        else:
            fill = '#e84444'  # '#f65050'

        zeroHeight = 0
        height = hours * self.hourHeight
        # when hours/hourHeight == 0
        if self.zeroHeight < 1:
            zeroHeight = self.zeroHeight * self.hourHeight

        height = max(height, zeroHeight)
        dateTag = self.makeDayTag(day.date)

        rect = self.canvas.create_rectangle(
            pastX
            , self.baseLine
            , pastX + dayWidth
            , self.baseLine - height
            , fill=fill
            , width=0
            , tags=(dateTag, 'normal')
        )

        # self.canvas.tag_bind(rect, '<ButtonPress-1>', self.onCnvEnter)

        if socialised != 0:
            if day.getValid() == True:
                wfill = '#95b3ef'  # '#6699FF'
            else:
                wfill = '#f48686'  # '#ff5050'

            lightrect = self.canvas.create_rectangle(
                pastX
                , self.baseLine - (hours - socialised) * self.hourHeight
                , pastX + dayWidth
                , self.baseLine - hours * self.hourHeight
                , fill=wfill
                , width=0
                , tags=(dateTag, 'socialised')
            )

            """
            self.canvas.tag_bind(
                lightrect, '<ButtonPress-1>', self.onCnvEnter
                )
            """

        # print(dateTag)