import inspect

from deliveries.views import *

BUYER_DELIVERY_METHODS = [
    (m.__name__, m.label()) for m in locals().values() if
    inspect.isclass(m) and m is not BaseDelivery and issubclass(m, BaseDelivery)]
