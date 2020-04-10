import inspect

from deliveries.views import *

BUYER_DELIVERY_METHODS = [
    # TODO maybe this should be m.__name__, m.label() - but I don't see the value in
    #  creating a label method that just returns name to add it here @MichaelJonaitis
    #  see HttpPostDelivery.label() - commented out
    (m.__name__, m.__name__) for m in locals().values() if
    inspect.isclass(m) and m is not BaseDelivery and issubclass(m, BaseDelivery)]
