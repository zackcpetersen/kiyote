class ContractRelationException(Exception):
    pass


class ContractRelationIsCappedException(ContractRelationException):
    def __init__(self, leads_count, cap):
        self.leads_count = leads_count
        self.cap = cap

    def __str__(self):
        return 'Contract Relation: {} - Leads Count: {} - {}'.format(self,
                                                                     self.leads_count,
                                                                     self.cap)
