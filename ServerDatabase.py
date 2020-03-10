from Transaction import Transaction

import os
import pymysql
import getpass
import hashlib
import string
import random
import argparse
import hmac


class User(object):
    def __init__(self, ID, username, origin, database=None):
        assert '-' not in username
        assert '-' not in origin

        self.id = ID
        self.origin = origin
        self.username = username
        self.database = database

    def assignDatabase(self, database):
        self.database = database

    def getLastestTx(self):
        assert self.database is not None
        return self.database.getLastestTx(self.username)

    @property
    def identity(self):
        return f"{self.username}-{self.origin}"

    @staticmethod
    def fromIdentity(identity):
        username, origin = identity.split('-')
        return username, origin

    def __repr__(self):
        return "User(ID='%s')" % self.id


class ServerDatabase(object):
    def __init__(self):
        self.database = pymysql.connect(
            host='localhost', user='tracker',
            passwd=os.environ.get('PYTRACKER_DB_PASSWD', ''), db='pyTracker'
        )

        self.users = {}
        self.cursor = self.database.cursor()

    def executeQuery(self, *args, **kwargs):
        self.database.ping(reconnect=True)
        self.cursor.execute(*args, **kwargs)

    def randomString(self, length=10):
        """Generate a random string of fixed length """
        chars = string.ascii_letters + string.digits
        return ''.join(
            random.choice(chars)
            for i in range(length)
        )

    def getLastestTx(self, username):
        self.executeQuery("""
            SELECT (
                ID, stamp, hash, origin, operation, data
            ) FROM transactions WHERE username = %s
            ORDER BY stamp DESC LIMIT 1
        """, (username,))

        result = self.cursor.fetchone()
        if result is None:
            return

        ID, stamp, hash, origin, operation, data = result
        transaction = Transaction(
            origin=origin, slotHash=hash, rawdata=data,
            operation=operation, syncHash=True, syncID=ID,
            syncStamp=stamp
        )

        rawtx = transaction.encode()
        return rawtx

    def identityLogin(self, identity):
        username, origin = identity.split('-')
        self.executeQuery("""
            SELECT ID, passHash, salt FROM users
            WHERE username = %s
        """, (username,))

        result = self.cursor.fetchone()
        if result is None:
            return

        ID, passHash, salt = result
        user = User(ID, username, origin, database=self)
        return user

    def login(self, username, origin, password):
        self.executeQuery("""
            SELECT ID, passHash, salt FROM users
            WHERE username = %s
        """, (username,))

        result = self.cursor.fetchone()
        if result is None:
            return

        ID, passHash, salt = result
        actualHash = self.makeHash(username, password, salt)
        ID = int(ID)

        if actualHash == passHash:
            user = User(ID, username, origin, database=self)
            self.users[ID] = user
            return user

    def findByID(self, ID):
        if ID not in self.users:
            return None

        return self.users[ID]

    def makeHash(self, username, password, salt):
        salt = salt.encode('utf-8')
        username = username.encode('utf-8')
        password = password.encode('utf-8')
        h = hmac.new(username, password, hashlib.sha256)
        h.update(salt)
        return h.hexdigest()

    def addUser(self, username, password):
        salt = self.randomString(16)
        passHash = self.makeHash(username, password, salt)
        self.executeQuery("""
            INSERT INTO users (username, passHash, salt)
            VALUES (%s ,%s, %s)
        """, (
            username, passHash, salt
        ))

        self.database.commit()

    def manualInputUser(self):
        username = input("username: ")
        password = getpass.getpass()
        self.addUser(username, password)

    def attachDeviceToUser(self, username, device):
        self.executeQuery("""
            INSERT INTO devices (username, deviceMAC)
            VALUES (%s ,%s)
        """, (username, device))
        self.database.commit()

    def manualAttachDeviceToUser(self):
        username = input("username: ")
        device = input("device-origin: ")
        self.attachDeviceToUser(username, device)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--useradd', action="store_true")
    parser.add_argument('--devicebind', action="store_true")
    args = parser.parse_args()

    database = ServerDatabase()

    if args.useradd:
        database.manualInputUser()
    if args.devicebind:
        database.manualAttachDeviceToUser()


