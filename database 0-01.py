import shelve

class database(object):
    def __init__(self):
        self.db = None

    def open(self,dbName):
        self.db = shelve.open(dbName,'rw')

    def write(self,name,histObject):
        assert name not in self.db
        self.db[name] = []
        
        for k in range(len(histObject)):
            day = histObject[k]
            
