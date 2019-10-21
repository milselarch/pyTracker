import importlib
import sqlite3
import time
import json

import config

conf = config.config()
txtHistory = importlib.__import__('txtHistory')
History = importlib.__import__('History')


def transpile(src, dest):
    inHist, outHist = History.History(), History.History()
    outHist.openDatabase(dest, makeTables=True)
    inHist.read(src)

    maxDuration = 0
    for day in inHist.days:
        #print(day, day.valid)
        timestamp = time.mktime(day.getDatetime().timetuple())
        epochDays = day.getEpochDays()
        dayStatus = day.valid
        timePassed = 300

        #print(epochDays, day.date, day.fake)
        cursor.execute("""
            INSERT INTO days (
                epochDays, status, comment
            ) VALUES (?, ?, ?)
        """, (
            epochDays, dayStatus, "\n".join(day.reasons)
        ))

        for timeSlot in day.timeSlots:
            slotName = timeSlot.name
            duration = timeSlot.getDuration()
            surplus = timeSlot.surplus
            slotstamp = timestamp + timePassed
            maxDuration = max(timePassed, maxDuration)
            assert timePassed < 3600 * 24

            cursor.execute("""
                INSERT INTO timeslots (
                    epochDays, stamp, origin, title, duration,
                    surplus, saved, ordering
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?
                )
            """, (
                epochDays, slotstamp, conf["ID"], slotName,
                duration, surplus, True, slotstamp
            ))

            timePassed += duration + 60

    print("MAX DURATION", maxDuration / 3600)
    db.commit()
    db.close()


if __name__ == "__main__":
    # "D:\Google Drive\Python\pyTracker\slot history.txt",
    transpile(
        "./slot-history-new.txt",
        "history.db"
    )
