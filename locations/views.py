from django.shortcuts import render

# Create your views here.
class GeoPostcodesCsvImporter(object):
    def __init__(self, filepath):
        self.filepath = filepath

    def get_country(self, row):
        name_column = 'country'
        code_column = 'iso'
        return row[name_column], row[code_column]

    def get_region(self, row):
        name_column = 'region1'
        code_column = 'iso2'
        name = row[name_column]
        code = row[code_column]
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
