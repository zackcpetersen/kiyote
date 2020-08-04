class ContractUpdateStatusController:
    def __init__(self, status, contracts, serializer):
        self.status = status
        self.contracts = contracts
        self.serializer = serializer

    def update_contracts(self):
        self.contracts.update(status=self.status)
        serializer = self.serializer(self.contracts, many=True)
        return serializer.data
