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
    inHist = History.History()
    inHist.read(src)
    inHist.exportDbFile(dest)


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
        '--create', nargs='?', const='blank.db', type=str,
        default=False
    )

    # python3.6 history-transpiler.py --create blank.db
    # python3.6 history-transpiler.py --infile sample.txt --outfile potato.db
    # python3.8 history-transpiler.py --infile 170521.txt --outfile potato.db
    # "D:\Google Drive\Python\pyTracker\slot history.txt",
    args = parser.parse_args()
    if args.create:
        create(args.create)
    else:
        transpile(args.infile, args.outfile)
