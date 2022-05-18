from rest_framework.exceptions import APIException


class BrandNotFoundException(APIException):
    status_code = 409

    def __init__(self, brand):
        self.detail = f'Brand with pk {brand} not found.'


class ProductException(APIException):
    status_code = 409

    def __init__(self, product, attr, value):
        self.title = 'Product Exception'
        self.detail = f'{product} does not have {attr} value {value}'
