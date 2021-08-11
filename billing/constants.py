INVOICE_PENDING_STATUS = BILL_PENDING_STATUS = 'pending'
INVOICE_SUCCESS_STATUS = BILL_SUCCESS_STATUS = 'success'
INVOICE_FAILED_STATUS = BILL_FAILED_STATUS = 'failed'

INVOICE_STATUSES = (
    (INVOICE_PENDING_STATUS, 'Pending'),
    (INVOICE_SUCCESS_STATUS, 'Success'),
    (INVOICE_FAILED_STATUS, 'Failed')
)

BILL_STATUSES = (
    (BILL_PENDING_STATUS, 'Pending'),
    (BILL_SUCCESS_STATUS, 'Success'),
    (BILL_FAILED_STATUS, 'Failed')
)

TYPE_SOLD = 'sold'
TYPE_REJECTED = 'rejected'
TYPE_RETURNED = 'returned'

LINE_ITEM_TYPES = (
    (TYPE_SOLD, 'Sold'),
    (TYPE_REJECTED, 'Rejected'),
    (TYPE_RETURNED, 'Returned')
)

bill_header_row = ['description', 'quantity', 'unit_price', 'amount_usd']
invoice_header_row = ['description', 'quantity', 'average_price', 'amount_usd']
