XERO_TOKEN_EXAMPLE_RESPONSE = {
    'id_token': 'test-id-token',
    'access_token': 'test-access-token',
    'expires_in': 1800, 'token_type': 'Bearer',
    'refresh_token': 'test-refresh-token',
    'scope': 'openid profile email accounting.transactions offline_access'}

XERO_EXAMPLE_REDIRECT_PARAMS = {
    'code': 'test-code',
    'state': 'test-state',
    'scope': 'openid',
}

XERO_INVOICE_EXAMPLE_RESPONSE = {
    "Id": "7185ebac-b29a-41a4-b77a-8c4727878105",
    "Status": "OK",
    "ProviderName": "Dev Neutron",
    "DateTimeUTC": "/Date(1635265330544)/",
    "Invoices": [
        {
            "Type": "ACCREC",
            "InvoiceID": "7ece9944-50de-4dcb-a638-dce894299e0d",
            "InvoiceNumber": "INV-2491",
            "Reference": "",
            "Prepayments": [],
            "Overpayments": [],
            "AmountDue": 5250,
            "AmountPaid": 0,
            "SentToContact": False,
            "CurrencyRate": 1,
            "IsDiscounted": False,
            "HasErrors": False,
            "Contact": {
                "ContactID": "ddb3a11e-2beb-487b-9ed1-51c811c6ed5f",
                "ContactStatus": "ACTIVE",
                "Name": "Test Org",
                "FirstName": "yo",
                "LastName": "mamma",
                "EmailAddress": "zack@neutroninteractive.com",
                "BankAccountDetails": "",
                "Addresses": [
                    {
                        "AddressType": "STREET",
                        "City": "",
                        "Region": "",
                        "PostalCode": "",
                        "Country": "",
                        "AttentionTo": ""
                    },
                    {
                        "AddressType": "POBOX",
                        "City": "",
                        "Region": "",
                        "PostalCode": "",
                        "Country": "",
                        "AttentionTo": ""
                    }
                ],
                "Phones": [
                    {
                        "PhoneType": "DEFAULT",
                        "PhoneNumber": "",
                        "PhoneAreaCode": "",
                        "PhoneCountryCode": ""
                    },
                    {
                        "PhoneType": "DDI",
                        "PhoneNumber": "",
                        "PhoneAreaCode": "",
                        "PhoneCountryCode": ""
                    },
                    {
                        "PhoneType": "FAX",
                        "PhoneNumber": "",
                        "PhoneAreaCode": "",
                        "PhoneCountryCode": ""
                    },
                    {
                        "PhoneType": "MOBILE",
                        "PhoneNumber": "",
                        "PhoneAreaCode": "",
                        "PhoneCountryCode": ""
                    }
                ],
                "UpdatedDateUTC": "/Date(1634673771343+0000)/",
                "ContactGroups": [],
                "IsSupplier": False,
                "IsCustomer": True,
                "SalesTrackingCategories": [],
                "PurchasesTrackingCategories": [],
                "ContactPersons": [],
                "HasValidationErrors": False
            },
            "DateString": "2021-10-26T00:00:00",
            "Date": "/Date(1635206400000+0000)/",
            "DueDateString": "2021-10-26T00:00:00",
            "DueDate": "/Date(1635206400000+0000)/",
            "BrandingThemeID": "a8ca0c74-9a81-41f1-8785-9024a0da6d15",
            "Status": "SUBMITTED",
            "LineAmountTypes": "Exclusive",
            "LineItems": [
                {
                    "Description": "UEI",
                    "UnitAmount": 10,
                    "TaxType": "NONE",
                    "TaxAmount": 0,
                    "LineAmount": 1750,
                    "AccountCode": "4001",
                    "Tracking": [],
                    "Quantity": 175,
                    "LineItemID": "902598ad-6629-457c-9017-b94c37758845",
                    "ValidationErrors": []
                },
                {
                    "Description": "Capped",
                    "UnitAmount": 10,
                    "TaxType": "NONE",
                    "TaxAmount": 0,
                    "LineAmount": 3500,
                    "AccountCode": "4001",
                    "Tracking": [],
                    "Quantity": 350,
                    "LineItemID": "bbbc8f4c-e5b7-499e-8913-c8685db0092c",
                    "ValidationErrors": []
                }
            ],
            "SubTotal": 5250,
            "TotalTax": 0,
            "Total": 5250,
            "UpdatedDateUTC": "/Date(1635265330490+0000)/",
            "CurrencyCode": "USD"
        }
    ]
}

XERO_CONNECTIONS_EXAMPLE_RESPONSE = [
    {
        'id': 'c074c988-9049-46b6-96b6-82f713be1e80',
        'authEventId': '8eee916f-d688-4f9f-9496-2eed75316d99',
        'tenantId': 'bad669b3-566b-4938-84e7-28d307512f48',
        'tenantType': 'ORGANISATION',
        'tenantName': 'Neutron Interactive',
        'createdDateUtc': '2021-10-19T21:02:25.7905770',
        'updatedDateUtc': '2021-10-19T21:02:25.7923100'
    }
]
