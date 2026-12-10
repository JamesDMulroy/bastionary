import backup

class Database:
    def __init__(self, db_name):
        self.db_name = db_name
        self.data = {}

    def get(self, key):
        return backup.load(self, self.__class__.__name__, self.db_name, key)

    def save(self, data):
        backup.save(self, self.__class__.__name__, self.db_name, data)
