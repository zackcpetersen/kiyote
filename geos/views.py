import csv
import io


class GeoCsvHandler(object):
    def __init__(self, uploaded_file):
        self.locations_list = list()
        self.csv_importer(uploaded_file)

    def csv_importer(self, uploaded_file):
        decoded_file = uploaded_file.read().decode('utf-8')
        file_data = csv.reader(io.StringIO(decoded_file, newline=None))
        locations_list = self.locations_list
        for row in file_data:
            if len(row):
                locations_list.append(row[0].lower())
