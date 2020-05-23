from sys import stdout

import uuid
import hashlib
import os

import string
import random
import yaml
import copy

"""
load config data from gitignored config.yml file
access by using conf[key] where conf is instance of config
"""

# 167275815788986 => '9822ef9461ba'
MAC_ADDR = hex(uuid.getnode()).replace('0x', '')
MAC_HASH = hashlib.sha256(MAC_ADDR.encode('utf-8')).hexdigest()


def randstr(N=32):
    return ''.join(random.choices(
        string.ascii_letters + string.digits, k=N
    ))


class config(object):
    TEMPLATE = {
        'text-file': None,
        'sqlite-file': None,
        'cheaklist-file': None,
        'secret': randstr(32),
        'ID': MAC_HASH
    }

    filename = 'data/config.yml'

    def __init__(self, filename=None):
        self.data = copy.copy(self.TEMPLATE)
        print('CONFIG FILE NAME', filename)
        if filename is not None:
            type(self).filename = filename

        try:
            self.open()
        except FileNotFoundError:
            self.makeDefaults()

    def __getitem__(self, item):
        return self.data[item]

    def __setitem__(self, key, value):
        assert (key in self.data)
        self.data[key] = value

    def update(self):
        try:
            self.open()
        except FileNotFoundError:
            print("ERR: CONFIG FILE NOT FOUND")

        for key in self.data:
            #print(self.data)
            current = self.data[key]

            if current is None:
                self.data[key] = input(key + ": ")
            else:
                param = input(key + " [%s]" % current + ": ")

                if param == "":
                    self.data[key] = current
                else:
                    self.data[key] = param

        self.writeOut()

    def open(self):
        fileData = open(self.filename).read()
        fileData = fileData.replace('\t', ' ' * 4)
        data = yaml.load(fileData)

        if data is not None:
            for key in data:
                if key in self.data:
                    self.data[key] = data[key]

        print(self.data)

    def makeDefaults(self):
        print("KEY IN CONFIGS")

        for key in self.data:
            current = self.data[key]
            isatty = stdout.isatty()

            if isatty:
                param = input(f"{key} [{current}]: ")
                param = current if param == "" else param
            else:
                param = current

            # print('KEY_VALE', key, param, self.data)
            self.data[key] = param

        self.writeOut()

    def writeOut(self):
        print('WRITEOUT', self.filename, self.data)
        with open(self.filename, 'w') as outfile:
            yaml.dump(self.data, outfile, default_flow_style=False)

    def getDefaultFile(self):
        txtname = self['text-file']
        sqlname = self['sqlite-file']

        if sqlname is not None:
            filename = sqlname.replace('/', os.sep)
        elif txtname is not None:
            filename = txtname.replace('/', os.sep)
        else:
            filename = __file__.replace('/', os.sep)
            filename = filename[:filename.rindex(os.sep)+1]
            filename += 'slot history.txt'

        return filename


if __name__ == '__main__':
    conf = config()
    conf.update()
