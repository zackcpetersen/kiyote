from rest_framework.exceptions import APIException


class GeoLocationNotFoundException(APIException):
    status_code = 409

    def __init__(self, contract, location):
        self.detail = 'Location for {} not found in {}'.format(location,
                                                               contract)


class GeoLocationNotExists(APIException):
    status_code = 409

    def __init__(self, locations_list):
        self.detail = 'Location(s) matching codes {} does/do not exist ' \
                      'in database'.format(locations_list)


class GeoAddLocationByCityNotAllowed(APIException):
    status_code = 409

    def __init__(self, locations_list):
        self.detail = 'Adding locations by city code not allowed: {}'.format(
            locations_list)
