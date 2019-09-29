import importlib
import sqlite3
import time
import json

import config

conf = config.config()
txtHistory = importlib.__import__('history parser')


def transact(cursor, command, params, origin=None):
    if origin == None:
        origin = conf["ID"]

    cursor.execute(command, params)
    transaction = {
        "command": command,
        "params": params
    }

    cursor.execute("""
        INSERT INTO transactions (
            epochDays, stamp, origin, name
        ) VALUES (
            ?, ?, ?, ?, ?
        )
    """, (
        epochDays, timestamp, conf["ID"], slotName
    ))


def transpile(src, dest):
    hist = txtHistory.History()
    hist.read(src)
    db = sqlite3.connect(dest)
    cursor = db.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS timeslots(
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            epochDays INTEGER NOT NULL,
            stamp TIMESTAMP UNIQUE DEFAULT NULL,
            origin TEXT NOT NULL,
            ordering INTEGER UNIQUE NOT NULL,
            title TEXT NOT NULL,
            duration INTEGER NOT NULL,
            surplus INTEGER NOT NULL,
            syncID INTEGER UNIQUE DEFAULT NULL,
            syncHash VARCHAR(512) DEFAULT NULL,
            saved BOOLEAN DEFAULT FALSE NOT NULL
            );
            
        CREATE TABLE IF NOT EXISTS days(
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            epochDays INTEGER UNIQUE NOT NULL,
            status TEXT NOT NULL,
            comment TEXT DEFAULT "" NOT NULL
            );
            
        CREATE TABLE IF NOT EXISTS transactions(
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            stamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            localID INTEGER NOT NULL,
            syncID INTEGER UNIQUE DEFAULT NULL,
            slotHash VARCHAR(512) DEFAULT NULL,
            syncHash VARCHAR(512) DEFAULT NULL,
            operation VARCHAR(128) NOT NULL,
            data TEXT NOT NULL,
            
            FOREIGN KEY (localID) REFERENCES timeslots(ID)
            );
        """)

    maxDuration = 0

    for day in hist.days:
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
