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


class BuyerContractDuplicateFieldException(BuyerContractFormException):
    def __init__(self, buyer_contract, ancestor, field):
        self.buyer_contract = buyer_contract
        self.ancestor = ancestor
        self.field = field

    def __str__(self):
        return '{} - {} - {}'.format(self.buyer_contract, self.ancestor, self.field)
