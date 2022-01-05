CREATE = 'create'
UPDATE = 'update'
DELETE = 'delete'

ACTION_CHOICES = (
    (CREATE, 'Create'),
    (UPDATE, 'Update'),
    (DELETE, 'Delete')
)

# Change Log currently exists on these models
# Billing/ InvoiceBaseModel, LineItemBaseModel
# Buyers/ BuyerGroup, Offer, Portal
# Clients/ Client
# Contracts/ Vertical, Tag, Contract, ContractRelation
# Deliveries/ BaseDeliveries, BuyerDeliveries, IntegrationDeliveries
# Organizations/ Organizations
# Products / BaseProduct