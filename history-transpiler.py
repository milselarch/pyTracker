import importlib
import argparse
import sqlite3
import time
import json

import config

conf = config.config()
txtHistory = importlib.__import__('TxtHistory')
History = importlib.__import__('History')


def create(dest):
    outHist = History.History(fake_time=True)
    outHist.openDatabase(dest, makeTables=True)
    outHist.commit()


def transpile(src, dest):
    startTime = time.time()
    inHist = History.History()
    outHist = History.History(fake_time=True)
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

        day.setfake()
        outHist.dayEdit(day, ignoreFake=True, commit=False)

        for timeSlot in day.timeSlots:
            if turn % 100 == 0:
                print(f"TURN {turn} {day.date} {day.getIsFake()}")

            slotName = timeSlot.name
            duration = timeSlot.getDuration()
            surplus = timeSlot.surplus
            slotstamp = 1000 * (timestamp + timePassed)
            maxDuration = max(timePassed, maxDuration)
            # assert timePassed < 3600 * 24

            outHist.slotRawMake(
                epochDays, slotName, duration, surplus,
                saved=True, parentDay=day, tieToParent=False,
                stamp=slotstamp, ordering=slotstamp, commit=False
            )

            timePassed += duration + 60
            slotID += 1
            turn += 1

    outHist.commit()
    endTime = time.time()
    duration = endTime - startTime
    timePerSlot = duration / turn

    print("MAX DURATION", maxDuration / 3600)
    print(f"TIME TAKEN {round(duration, 2)}s")
    print(f"TIME PER SLOT {round(timePerSlot, 5)}s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--infile', nargs='?',
        const='./slot-history-new.txt', type=str
    )
    parser.add_argument(
        '--outfile', nargs='?', const='history.db', type=str
    )
    parser.add_argument(
        '--create', action='store_true'
    )

    # python3.6 history-transpiler.py --infile sample.txt --outfile potato.db
    # "D:\Google Drive\Python\pyTracker\slot history.txt",
    args = parser.parse_args()
    if args.create:
        create(args.outfile)
    else:
        transpile(args.infile, args.outfile)
