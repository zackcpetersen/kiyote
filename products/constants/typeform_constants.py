TYPEFORM_QUESTION_MAPPING = {
    'C6dD1LSt2IUp': 'name',
    'G9vj89Sqrbnk': 'email',
    '9gXg6oC96uzc': 'phone',
    'ztgFMWkLHliD': 'postal_code',
    'eOmF0I40g2vp': 'employment_status',
    '5ON6oWHIe8Fp': 'start_time',
    'PI85XSFMwDWR': 'work_values',
    'r1pEsRFGad15': 'work_type',
    't4kgrExtOckI': 'hobbies_interests'
}

CHOICE_FIELD_MAPPINGS = {
    # Work Values
    'PI85XSFMwDWR': {
        'Competitive Pay': 'pay',
        'Benefits (insurance, 401k, etc)': 'benefits',
        'Paid time off': 'paid_time_off',
        'Culture': 'culture',
        'Growth opportunities': 'growth',
        'Working with a Team': 'team',
        'Working Individually': 'individual'
    },
    # Employment Status
    'eOmF0I40g2vp': {
        'Job Seeking': 'job_seeking',
        'In School': 'student',
        'Retired': 'retired',
        'Caregiver': 'caregiver',
        'Unemployed': 'unemployed',
        'Employed': 'employed'
    },
    # Work Types
    'r1pEsRFGad15': {
        'Caregiver': 'caregiver',
        'Cashier': 'cashier',
        'Catering': 'catering',
        'Cleaning': 'cleaning',
        'Construction': 'construction',
        'Customer Service': 'customer_service',
        'Delivery Driver': 'delivery_driver',
        'Electrical': 'electrical',
        'Events': 'events',
        'General Labor': 'general',
        'Hairstylist': 'hairstylist',
        'HVAC': 'hvac',
        'Mechanic': 'mechanic',
        'Medical': 'medical',
        'Plumbing': 'plumbing',
        'Restaurant': 'restaurant',
        'Retail': 'retail',
        'Transportation': 'transportation',
        'Warehouse': 'warehouse'
    },
    '5ON6oWHIe8Fp': {
        'Now': 'now',
        'Within 1 month': 'less_than_1_month',
        '1-3 months': '1_to_3_months',
        '3-6 months': '3_to_6_months',
        '6+ months': 'more_than_6_months'
    }
}

EMPLOYMENT_CHOICES = (
    ('job_seeking', 'Job Seeking'),
    ('student', 'Student'),
    ('retired', 'Retired'),
    ('caregiver', 'Caregiver'),
    ('unemployed', 'Unemployed'),
    ('employed', 'Employed')
)

WORK_VALUES = (
    ('pay', 'Pay'),
    ('benefits', 'Benefits'),
    ('paid_time_off', 'Paid Time Off'),
    ('culture', 'Culture'),
    ('growth', 'Growth'),
    ('team', 'Working with a team'),
    ('individual', 'Working on your own'),
    ('other', 'Other'),
)

START_TIME = (
    ('now', 'Now'),
    ('less_than_1_month', 'Less than one month'),
    ('1_to_3_months', 'One to three months'),
    ('3_to_6_months', 'Three to six months'),
    ('more_than_6_months', 'More than six months'),
)

EXAMPLE_TYPEFORM_REQUEST = {
    "event_id": "01FP8ZFNHWQ6Q11V10J56D4W30",
    "event_type": "form_response",
    "form_response": {
        "form_id": "Vg8Qvxns",
        "token": "01FP8ZFNHWQ6Q11V10J56D4W30",
        "landed_at": "2021-12-06T22:57:58Z",
        "submitted_at": "2021-12-06T22:57:58Z",
        "hidden": {
            "address": "123 tall st",
            "area_of_interest": "9",
            "campaign": '',
            "city": "salt lake city",
            "education_level": "hidden_value",
            "email": "my_email@email.com",
            "first_name": "tester",
            "gender": "m",
            "hs_grad_year": "2014",
            "last_name": "testerson",
            "phone": "4804206969",
            "postal_code": "84102",
            "siteflavor": "careerspeed",
            "state": "ut",
            "work_type": "transportation",
            "ip_address": "127.0.0.1",
            "vertical": "employment"
        },
        "definition": {
            "id": "Vg8Qvxns",
            "title": "Generic JobSeeker Email",
            "fields": [
                {
                    "id": "PI85XSFMwDWR",
                    "title": "What do you value in a job opportunity?",
                    "type": "multiple_choice",
                    "allow_multiple_selections": True,
                    "allow_other_choice": True,
                    "ref": "3c46a167-6df8-45d0-82a6-2474c69acb48",
                    "properties": {},
                    "choices": [
                        {
                            "id": "04ZcclEO1Oly",
                            "label": "Competitive Pay"
                        },
                        {
                            "id": "QDDV1APXluPQ",
                            "label": "Benefits (insurance, 401k, etc)"
                        },
                        {
                            "id": "m5Za2YyEfS2k",
                            "label": "Paid time off"
                        },
                        {
                            "id": "MI5rSpemkNXV",
                            "label": "Culture"
                        },
                        {
                            "id": "LLOHPWz7uJ6Z",
                            "label": "Growth opportunities"
                        },
                        {
                            "id": "hDC5Y3dSpkyb",
                            "label": "Working with a Team"
                        },
                        {
                            "id": "w356rlErMDKO",
                            "label": "Working Individually"
                        }
                    ]
                },
                {
                    "id": "eOmF0I40g2vp",
                    "title": "What is your current employment status?",
                    "type": "multiple_choice",
                    "allow_multiple_selections": True,
                    "ref": "01FNWF4SNB268VAKVDC5TK2XKJ",
                    "properties": {},
                    "choices": [
                        {
                            "id": "FiZR1eo1FyhJ",
                            "label": "Job Seeking"
                        },
                        {
                            "id": "NJ1cQBXdjxnK",
                            "label": "In School"
                        },
                        {
                            "id": "j72hKzoToUVa",
                            "label": "Retired"
                        },
                        {
                            "id": "0EnOILj5ZJcq",
                            "label": "Caregiver"
                        },
                        {
                            "id": "Yl5xIUukrfmd",
                            "label": "Unemployed"
                        },
                        {
                            "id": "Ut9ZDhq9H5cl",
                            "label": "Employed"
                        }
                    ]
                },
                {
                    "id": "r1pEsRFGad15",
                    "title": "What type of work interests you?",
                    "type": "multiple_choice",
                    "allow_multiple_selections": True,
                    "allow_other_choice": True,
                    "ref": "e52b9d6a-22fe-47b9-bbed-040f9e5be4a3",
                    "properties": {},
                    "choices": [
                        {
                            "id": "aod6rH4170Nl",
                            "label": "Caregiver"
                        },
                        {
                            "id": "eVRhojoV2GMc",
                            "label": "Cashier"
                        },
                        {
                            "id": "EiWdJz3goi7X",
                            "label": "Catering"
                        },
                        {
                            "id": "2YUbTaw4QYXO",
                            "label": "Cleaning"
                        },
                        {
                            "id": "SVqpXDj8zCew",
                            "label": "Construction"
                        },
                        {
                            "id": "t4cbBvDEDgJF",
                            "label": "Customer Service"
                        },
                        {
                            "id": "X98pU0eIqL8E",
                            "label": "Delivery Driver"
                        },
                        {
                            "id": "V9JZb514krnQ",
                            "label": "Electrical"
                        },
                        {
                            "id": "vzMs9L7iTSCv",
                            "label": "Events"
                        },
                        {
                            "id": "aaYQ0i7ESsnt",
                            "label": "General Labor"
                        },
                        {
                            "id": "RrXaQrKV71EG",
                            "label": "Hairstylist"
                        },
                        {
                            "id": "Vc526xxPL1iG",
                            "label": "HVAC"
                        },
                        {
                            "id": "ayQ0wfGs7Vdi",
                            "label": "Mechanic"
                        },
                        {
                            "id": "0KDNMhAMMoMD",
                            "label": "Medical"
                        },
                        {
                            "id": "A7cAYO99lrSi",
                            "label": "Plumbing"
                        },
                        {
                            "id": "BqqmFoOmyliW",
                            "label": "Restaurant"
                        },
                        {
                            "id": "J6hRj5qGem9C",
                            "label": "Retail"
                        },
                        {
                            "id": "5SMYYH27L8pY",
                            "label": "Transportation"
                        },
                        {
                            "id": "XiyMNS1lPzzC",
                            "label": "Warehouse"
                        }
                    ]
                },
                {
                    "id": "t4kgrExtOckI",
                    "title": "Tell us about your passion, what motivates you?\nWhat are your hobbies/interests?",
                    "type": "long_text",
                    "ref": "b45a90b8-343c-46d8-8c98-52b58a91c69e",
                    "properties": {}
                },
                {
                    "id": "5ON6oWHIe8Fp",
                    "title": "If presented with the ideal job opportunity, \nhow soon would you like to start working? ",
                    "type": "multiple_choice",
                    "ref": "b377e919-e255-43ef-8b9a-147b62b01f73",
                    "properties": {},
                    "choices": [
                        {
                            "id": "ewjSbdbhQyGr",
                            "label": "Now"
                        },
                        {
                            "id": "Ie0Cpob6bOFu",
                            "label": "Within 1 month"
                        },
                        {
                            "id": "ZIZoWknAz7ZK",
                            "label": "1-3 months"
                        },
                        {
                            "id": "jwNpIYAkb4dF",
                            "label": "3-6 months"
                        },
                        {
                            "id": "9gDZZ0euO62q",
                            "label": "6+ months"
                        }
                    ]
                },
                {
                    "id": "9gXg6oC96uzc",
                    "title": "What's your phone number? ",
                    "type": "phone_number",
                    "ref": "c0ffe08e-d78a-48e9-9c13-8be32800763c",
                    "properties": {}
                }
            ],
            "hidden": [
                "first_name",
                "last_name",
                "phone",
                "postal_code",
                "email",
                "area_of_interest",
                "work_type",
                "siteflavor",
                "campaign",
                "address",
                "city",
                "state",
                "education_level",
                "gender",
                "hs_grad_year"
            ]
        },
        "answers": [
            {
                "type": "choices",
                "choices": {
                    "labels": [
                        "Competitive Pay",
                        "Culture"
                    ]
                },
                "field": {
                    "id": "PI85XSFMwDWR",
                    "type": "multiple_choice",
                    "ref": "3c46a167-6df8-45d0-82a6-2474c69acb48"
                }
            },
            {
                "type": "choices",
                "choices": {
                    "labels": [
                        "Employed"
                    ]
                },
                "field": {
                    "id": "eOmF0I40g2vp",
                    "type": "multiple_choice",
                    "ref": "01FNWF4SNB268VAKVDC5TK2XKJ"
                }
            },
            {
                "type": "choices",
                "choices": {
                    "labels": [
                        "Transportation",
                        "Delivery Driver"
                    ]
                },
                "field": {
                    "id": "r1pEsRFGad15",
                    "type": "multiple_choice",
                    "ref": "e52b9d6a-22fe-47b9-bbed-040f9e5be4a3"
                }
            },
            {
                "type": "text",
                "text": "Lorem ipsum dolor",
                "field": {
                    "id": "t4kgrExtOckI",
                    "type": "long_text",
                    "ref": "b45a90b8-343c-46d8-8c98-52b58a91c69e"
                }
            },
            {
                "type": "choice",
                "choice": {
                    "label": "Now"
                },
                "field": {
                    "id": "5ON6oWHIe8Fp",
                    "type": "multiple_choice",
                    "ref": "b377e919-e255-43ef-8b9a-147b62b01f73"
                }
            },
            {
                "type": "phone_number",
                "phone_number": "+34123456789",
                "field": {
                    "id": "9gXg6oC96uzc",
                    "type": "phone_number",
                    "ref": "c0ffe08e-d78a-48e9-9c13-8be32800763c"
                }
            }
        ]
    }
}
