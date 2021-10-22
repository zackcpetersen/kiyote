from rest_framework.exceptions import APIException


class BrandNotFoundException(APIException):
    status_code = 409

    def __init__(self, brand):
        self.detail = 'Brand with pk {} not found.'.format(brand)


class CampusNotFoundException(APIException):
    status_code = 409

    def __init__(self, campus):
        self.detail = 'Campus with pk {} not found.'.format(campus)


class ProductException(APIException):
    status_code = 409

    def __init__(self, product, attr, value):
        self.detail = 'Product {} does not have {} value {}'.format(product, attr, value)
