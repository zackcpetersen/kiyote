import csv
import io


class LocationHandler(object):
    def __init__(self, filepath):
        self.locations_list = list()
        self.csv_importer(filepath)

    def csv_importer(self, filepath):
        file_data = csv.reader(
            io.StringIO(filepath.read().decode('utf-8')), delimiter='\n')
        locations_list = self.locations_list
        for row in file_data:
            locations_list.append(row[0])
