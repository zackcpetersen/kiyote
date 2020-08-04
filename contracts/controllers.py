class ContractUpdateStatusController:
    def __init__(self, status, contracts, serializer):
        self.status = status
        self.contracts = contracts
        self.serializer = serializer

    def update_contracts(self):
        response_data = {}
        for contract in self.contracts:
            contract.status = self.status
            contract.save()
            serializer = self.serializer(contract)
            response_data.update({
                serializer.data['id']: [serializer.data['name'], serializer.data['status']]
            })

        return response_data
