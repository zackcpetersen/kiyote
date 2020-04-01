class BuyerContractException(Exception):
    pass


class BuyerContractIsCappedException(BuyerContractException):
    def __init__(self, cap, contract, leads_count):
        self.cap = cap
        self.contract = contract
        self.leads_count = leads_count

    def __str__(self):
        return '{} | Leads Count: {} | {}'.format(self.cap,
                                                  self.leads_count,
                                                  self.contract)


class BuyerContractIsSuppressedException(BuyerContractException):
    def __init__(self, buyer_contract, partner_contract):
        self.buyer_contract = buyer_contract
        self.partner_contract = partner_contract

    def __str__(self):
        return '{} - {}'.format(self.buyer_contract, self.partner_contract)


class BuyerContractFormException(BuyerContractException):
    def __init__(self, buyer_contract, form_errors):
        self.buyer_contract = buyer_contract
        self.form_errors = form_errors

    def __str__(self):
        return '{} - {}'.format(self.buyer_contract, self.form_errors)


class BuyerContractGeoNotAllowedException(BuyerContractException):
    def __init__(self, geo, contracts_with_locations):
        self.geo = geo
        self.contracts_with_locations = [contract for contract in
                                         contracts_with_locations]

    def __str__(self):
        return 'Geo locations not allowed for {}. Family BuyerContract {} ' \
               'already has locations'.format(
                self.geo, self.contracts_with_locations)
