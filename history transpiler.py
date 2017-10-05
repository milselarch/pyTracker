import importlib
import sqlite3

txtHistory = importlib.__import__('history parser')

def transpile(src, dest):
    hist = txtHistory.History()
    hist.read(src)
    db = sqlite3.connect(dest)

    cursor = db.cursor()
    cursor.executescript(
        """
        CREATE TABLE IF NOT EXISTS timeslots(
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            epochDays INTEGER NOT NULL,  
            stamp TIMESTAMP DEFAULT NULL,
            origin TEXT NOT NULL,
            name TEXT NOT NULL,
            duration INTEGER NOT NULL
            );
            
        CREATE TABLE IF NOT EXISTS comments(
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            epochDays INTEGER NOT NULL,
            stamp TIMESTAMP DEFAULT NULL,
            origin TEXT NOT NULL,
            name TEXT NOT NULL,
            duration INTEGER NOT NULL
            );
            
        CREATE TABLE IF NOT EXISTS transactions(
            ID INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            stamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            operation TEXT NOT NULL,
            data TEXT NOT NULL
            )
        """
        )


    for day in hist.days:
        print(day)
        cursor.execute(
            
        )

    #db.commit()

if __name__ == "__main__":
    transpile("D:\Google Drive\Python\pyTracker\slot history.txt", "history.db")
