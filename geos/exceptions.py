from rest_framework.exceptions import APIException


class GeoLocationNotFoundException(APIException):
    status_code = 409

    def __init__(self, contract, location):
        self.title = 'Geo Location Exception'
        self.detail = 'Location {} not found in {}'.format(location,
                                                           contract)


class GeoLocationNotExistsException(APIException):
    status_code = 409

    def __init__(self, locations_list):
        self.detail = 'Locations matching codes {} do not exist ' \
                      'in database'.format(locations_list)


class GeoInheritedLocationsFound(APIException):
    status_code = 409

    def __init__(self, contract, locations):
        self.detail = 'Inherited Locations {} found in {}'.format(locations,
                                                                  contract)


class GeoAddLocationByInvalidScopeException(APIException):
    status_code = 409

    def __init__(self, locations_list):
        self.detail = 'Please only add locations by State or ' \
                      'Postal Code: {}'.format(locations_list)


class GeoContractNotFoundException(APIException):
    status_code = 409

    def __init__(self, geo):
        self.detail = 'Contract for Geo {} not found'.format(geo.pk)


class CannotRemoveGeoLocationNotFoundException(APIException):
    status_code = 409

    def __init__(self, locations):
        self.detail = 'Cannot remove locations {} not found in current ' \
                      'contract'.format(locations)
