from rest_framework.views import exception_handler
from rest_framework.exceptions import APIException

from buyers.exceptions import BuyerContractException


def neutron_exception_handler(exec, context):

    if isinstance(exec, BuyerContractException):
        # response = Response(exec.__str__(), status=400)
        exec = APIException(detail=exec)
        exec.status_code = 409

    response = exception_handler(exec, context)

    return response
