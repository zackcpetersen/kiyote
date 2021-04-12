from rest_framework.exceptions import APIException


class BrandNotFoundException(APIException):
    status_code = 409

    def __init__(self, brand):
        self.detail = 'Brand with pk {} not found.'.format(brand)


class CampusNotFoundException(APIException):
    status_code = 409

    def __init__(self, campus):
        self.detail = 'Campus with pk {} not found.'.format(campus)


class EducationProductAreaOfInterestException(APIException):
    status_code = 409

    def __init__(self, product, area_of_interest):
        self.detail = 'Product {} does not have Area of Interest {}'.format(
            product, area_of_interest)


class EducationProductDegreeLevelException(APIException):
    status_code = 409

    def __init__(self, product, degree_level):
        self.detail = 'Product {} does not have Degree Level {}'.format(
            product, degree_level)
