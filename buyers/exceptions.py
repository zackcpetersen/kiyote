class BuyerContractCapsException(Exception):
    def __init__(self, cap, contract, leads_count):
        self.cap = cap
        self.contract = contract
        self.leads_count = leads_count

    def __str__(self):
        return 'CAP: {} CONTRACT: {} LEADS: {}'.format(self.cap,
                                                       self.contract,
                                                       self.leads_count)
