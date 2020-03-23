import csv

from locations import constants


class GeoPostcodesCsvImporter(object):
    def __init__(self, filepath):
        self.filepath = filepath
        self.scopes = constants.SCOPE_HIERARCHY_CITIES[1:]
        self.locations = dict()

    def get_country(self, row):
        name_column = 'country'
        code_column = 'iso'
        return row[name_column], row[code_column]

    def get_region(self, row):
        name_column = 'region1'
        code_column = 'iso2'
        name = row[name_column]
        code = row[code_column]
        # state code comes in from csv as US-AL (example).
        # need to split and only take state code
        if '-' in code:
            code = code.split('-')[1]
        elif not len(code):
            return name
        else:
            raise ValueError('code handling of region code {} for {}'.format(
                code, name))
        return name, code

    def get_city(self, row):
        name_column = 'locality'
        return row[name_column]

    def get_postal_code(self, row):
        code_column = 'postcode'
        return row[code_column]

    @staticmethod
    def split_name_code(name_code):
        if isinstance(name_code, tuple):
            name, code = name_code
        else:
            name = code = name_code
        return name, code

    def get_scope_data(self, row, scope):
        # find associated helper method for getting scope data from row
        # (ie get_city)
        return getattr(self, 'get_{}'.format(scope))(row)

    def get_row_dict(self, row, scopes):
        row_dict = dict()
        for scope in scopes:
            scope_data = self.get_scope_data(row, scope)
            row_dict[scope] = scope_data
        return row_dict

    def get_csv_data(self):
        with open(self.filepath) as csvfile:
            file_data = csv.DictReader(csvfile, delimiter=';')
            csv_data = list()
            for row in file_data:
                row_dict = self.get_row_dict(row, self.scopes)
                if row_dict:
                    csv_data.append(row_dict)
            return csv_data

    def get_locations_tree_dict(self):
        csv_data = self.get_csv_data()
        for row in csv_data:
            location_dict = self.locations
            # get country/region lvl scopes
            for scope in self.scopes[:-2]:
                name_code = self.split_name_code(row[scope])
                location_dict = location_dict.setdefault(name_code, dict())

            name_code = self.split_name_code(row[self.scopes[-2]])
            locations_tree_dict = location_dict.setdefault(name_code, set())

            name_code = self.split_name_code(row[self.scopes[-1]])
            locations_tree_dict.add(name_code)
