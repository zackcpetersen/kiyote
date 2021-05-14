import csv
import io

from locations import constants
from locations.models import Location


class LocationsCsvImporter(object):
    def __init__(self, filepath):
        self.filepath = filepath
        self.scopes = constants.SCOPE_HIERARCHY[1:]
        self.locations = dict()
        self.locations_list = list()

    @staticmethod
    def get_country(row):
        name_column = 'country'
        code_column = 'iso'
        name = row[name_column]
        code = row[code_column]
        return name, code.lower()

    @staticmethod
    def get_region(row):
        name_column = 'region1'
        code_column = 'iso2'
        name = row[name_column]
        code = row[code_column]
        # state code comes in from csv as US-AL (example).
        # need to split and only take state code
        if '-' in code:
            code = code.split('-')[1]
        elif not len(code):
            return name, name.lower()
        else:
            raise ValueError('code handling of region code {} for {}'.format(
                code, name))
        return name, code.lower()

    @staticmethod
    def get_city(row):
        name_column = 'locality'
        name = row[name_column]
        return name, name.lower()

    @staticmethod
    def get_postal_code(row):
        code_column = 'postcode'
        postal_code = row[code_column]
        if len(postal_code) == 3:
            postal_code = '00{}'.format(postal_code)
        elif len(postal_code) == 4:
            postal_code = '0{}'.format(postal_code)
        return postal_code

    @staticmethod
    def split_name_code(name_code):
        if isinstance(name_code, tuple):
            name, code = name_code
        else:
            name = code = name_code
        return name, code

    def get_scope_data(self, row, scope):
        """
        find associated helper method for getting scope data from row
        (ie get_city)
        """
        return getattr(self, 'get_{}'.format(scope))(row)

    def get_row_dict(self, row, scopes):
        row_dict = dict()
        for scope in scopes:
            scope_data = self.get_scope_data(row, scope)
            row_dict[scope] = scope_data
        return row_dict

    def get_csv_data(self):
        with open(self.filepath) as csv_file:
            file_data = csv.DictReader(csv_file, delimiter=',')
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


class LocationHandler(object):
    def __init__(self, filepath, world_id=None):
        self.top_scope = constants.SCOPE_PLANET
        self.scopes = constants.SCOPE_HIERARCHY[1:]
        if not world_id:
            self.world = Location.get_or_create_earth()
        else:
            self.world = Location.objects.get(pk=world_id,
                                              scope=constants.SCOPE_PLANET)
        csv_importer = LocationsCsvImporter(filepath)
        csv_importer.get_locations_tree_dict()
        self.locations_tree_dict = csv_importer.locations

    def generate_locations(self):
        parent = self.world
        self.recurse_locations(parent, self.locations_tree_dict)

    def recurse_locations(self, parent, locations_tree_dict):
        scope = self.get_child_scope(parent)

        for name_code in locations_tree_dict:
            name, code = LocationsCsvImporter.split_name_code(name_code)
            if isinstance(locations_tree_dict, dict):
                new_parent = self._action_create_location(name, code, scope,
                                                          parent)
                if new_parent:
                    new_locations = locations_tree_dict[name_code]
                    self.recurse_locations(new_parent, new_locations)
            else:
                self._action_create_location(name, code, scope, parent)

    def get_child_scope(self, parent):
        if isinstance(parent, tuple):
            _, parent_scope = parent
        elif hasattr(parent, 'scope'):
            parent_scope = parent.scope
        else:
            parent_scope = parent

        if parent_scope == self.top_scope:
            return self.scopes[0]
        else:
            return self.scopes[self.scopes.index(parent_scope)+1]

    def _action_create_location(self, name, code, scope, parent):
        new_location = Location.objects.create(name=name, code=code,
                                               scope=scope, parent=parent,
                                               world=self.world)
        return new_location
