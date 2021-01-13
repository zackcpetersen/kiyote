from rest_framework.views import exception_handler
from rest_framework.exceptions import APIException

from buyers.exceptions import ContractException


def neutron_exception_handler(exec, context):

    if isinstance(exec, ContractException):
        exec = APIException(detail=exec)
        exec.status_code = 409

    response = exception_handler(exec, context)

    return response
