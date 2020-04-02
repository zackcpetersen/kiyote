class GeoLocationNotFoundException(Exception):
    def __init__(self, postal_code, contract):
        self.postal_code = postal_code
        self.contract = contract

    def __str__(self):
        return 'Location for {} not found in {}'.format(self.postal_code,
                                                        self.contract)
