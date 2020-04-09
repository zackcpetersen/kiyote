from rest_framework.exceptions import APIException


class GeoLocationNotFoundException(APIException):
    status_code = 409

    def __init__(self, contract, location):
        self.detail = 'Location for {} not found in {}'.format(location,
                                                               contract)


class GeoLocationNotExistsException(APIException):
    status_code = 409

    def __init__(self, locations_list):
        self.detail = 'Locations matching codes {} do not exist ' \
                      'in database'.format(locations_list)


class GeoAddLocationByCityNotAllowedException(APIException):
    status_code = 409

    def __init__(self, locations_list):
        self.detail = 'Adding locations by city code not allowed: {}'.format(
            locations_list)


class GeoNotFoundException(APIException):
    status_code = 409

    def __init__(self, geo_pk):
        self.detail = 'Geo not found for pk: {}'.format(geo_pk)
