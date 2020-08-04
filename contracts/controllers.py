class ContractUpdateStatusController:
    def __init__(self, status, contracts, serializer):
        self.status = status
        self.contracts = contracts
        self.serializer = serializer

    def update_contracts(self):
        self.contracts.update(status=self.status)
        response_data = []
        for contract in self.contracts:
            serializer = self.serializer(contract)
            response_data.append(serializer.data)

        return response_data
