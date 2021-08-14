XERO_USER_AUTHORIZATION_URL = 'https://login.xero.com/identity/connect/authorize?response_type=code&client_id=' \
                              '{client_id}&redirect_uri={redirect_url}&scope=offline_access openid profile email ' \
                              'accounting.transactions&state={state}'
XERO_REQUEST_AUTHORIZATION_URL = 'https://identity.xero.com/connect/token'
XERO_CONNECTIONS_ENDPOINT = 'https://api.xero.com/connections'


XERO_BASE_URL = 'https://api.xero.com/api.xro/2.0/'

XERO_INVOICE_SERVICE = 'Invoices?summarizeErrors=false'

XERO_INVOICES_API = '{}{}'.format(XERO_BASE_URL, XERO_INVOICE_SERVICE)

XERO_INVOICE_TYPE = 'ACCREC'
XERO_INVOICE_STATUS = 'SUBMITTED'


XERO_BILL_TYPE = 'ACCPAY'

XERO_REFUSALS_STANDARD = '1103.1'
XERO_REFUSALS_WCT = '1103.3'
XERO_PARTNER = '5200'

XERO_STANDARD = '4001'
XERO_WCT = '4003'

XERO_VERTICAL_TRACKING = 'Vertical'

XERO_VERTICAL_MAP = {
    'education': 'EDU',
    'mortgage': 'Mortgage',
    'solar': 'Solar'
}

XERO_DEPARTMENT_TRACKING = 'Department'

XERO_DEPARTMENT_MAP = {
    'web_submit': 'Partner - Web Submit',
    'call_center': 'Partner - Call Center'
}
