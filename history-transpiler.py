import importlib
import argparse
import sqlite3
import time
import json

import config

conf = config.config()
txtHistory = importlib.__import__('TxtHistory')
History = importlib.__import__('History')


def transpile(src, dest):
    inHist = History.History()
    outHist = History.History(fakeTime=True)
    outHist.openDatabase(dest, makeTables=True)
    slotID = outHist.slotMaxID()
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

        for timeSlot in day.timeSlots:
            if turn % 10 == 0:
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
                stamp=slotstamp, ordering=slotstamp,
                slotID=slotID
            )

            timePassed += duration + 60
            slotID += 1
            turn += 1

        outHist.commit()

    print("MAX DURATION", maxDuration / 3600)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--infile', nargs='?',
        const='./slot-history-new.txt', type=str
    )
    parser.add_argument(
        '--outfile', nargs='?', const='history.db', type=str
    )

    # python3.6 history-transpiler.py --infile sample.txt --outfile potato.db
    # "D:\Google Drive\Python\pyTracker\slot history.txt",
    args = parser.parse_args()
    transpile(args.infile, args.outfile)
