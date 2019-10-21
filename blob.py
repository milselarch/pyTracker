import datetime


def toDatestring(epochDays):
    epoch = datetime.datetime(1970, 1, 1)
    dateobj = epoch + datetime.timedelta(days=epochDays)
    string = dateobj.strftime("%d-%m-%Y")
    return string