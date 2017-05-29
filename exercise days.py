#reference date was a running day

import datetime

reference = (
    datetime.datetime(2017,5,12) -
    datetime.datetime(1970,1,1)
    ).days

print(reference)
now = datetime.datetime.utcnow()
print(now)

parity = (
    now -
    datetime.datetime(1970,1,1)
    ).days%2

if parity == 0:
    print('running day')
else:
    print('non-running day')

input('Enter to leave ')
