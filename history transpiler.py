import importlib
import sqlite3
import time
import json

import config

conf = config.config()
txtHistory = importlib.__import__('TxtHistory')
History = importlib.__import__('History')


def transpile(src, dest):
    inHist, outHist = History.History(), History.History()
    outHist.openDatabase(dest, makeTables=True)
    inHist.read(src)
    turn = 0

    maxDuration = 0
    for day in inHist.days:
        #print(day, day.valid)
        timestamp = time.mktime(day.getDatetime().timetuple())
        epochDays = day.getEpochDays()
        # print(epochDays, day.date, day.fake)
        timePassed = 300

        outHist.dayMake(day, ignoreFake=True)
        time.sleep(0.001)

        for timeSlot in day.timeSlots:
            print(f"TURN {turn} {day.date} {day.getIsFake()}")
            slotName = timeSlot.name
            duration = timeSlot.getDuration()
            surplus = timeSlot.surplus
            slotstamp = timestamp + timePassed
            maxDuration = max(timePassed, maxDuration)
            assert timePassed < 3600 * 24

            outHist.slotMake(
                epochDays, slotName, duration, surplus,
                saved=True, parentDay=day, tieToParent=False,
                stamp=slotstamp, ordering=slotstamp
            )

            timePassed += duration + 60
            time.sleep(0.001)
            turn += 1

        outHist.commit()

    print("MAX DURATION", maxDuration / 3600)


if __name__ == "__main__":
    # "D:\Google Drive\Python\pyTracker\slot history.txt",
    transpile(
        "./slot-history-new.txt",
        "history.db"
    )
