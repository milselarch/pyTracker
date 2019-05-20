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
            stamp TIMESTAMP DEFAULT NULL,
            origin TEXT NOT NULL,
            name TEXT NOT NULL,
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
            operation TEXT NOT NULL,
            data TEXT NOT NULL
            );
        """)

    for day in hist.days:
        #print(day, day.valid)
        timestamp = time.mktime(day.getDatetime().timetuple())
        epochDays = day.getEpochDays()
        dayStatus = day.valid

        #print(epochDays, day.date, day.fake)
        cursor.execute("""
            INSERT INTO days (
                epochDays, status, comment
            ) VALUES (?, ?, ?)
        """, (
            epochDays, dayStatus, "\n".join(day.reasons)
        ))

        for timeSlot in day.timeSlots:
            #print(timeSlot)
            slotName = timeSlot['name']
            duration = timeSlot['duration'] * 3600
            surplus = timeSlot['surplus']

            cursor.execute("""
                INSERT INTO timeslots (
                    epochDays, stamp, origin, name, duration,
                    surplus
                ) VALUES (
                    ?, ?, ?, ?, ?, ?
                )
            """, (
                epochDays, timestamp, conf["ID"], slotName,
                duration, surplus
            ))

    db.commit()
    db.close()


if __name__ == "__main__":
    # "D:\Google Drive\Python\pyTracker\slot history.txt",
    transpile(
        "D:\slot history.txt",
        "history.db"
    )
