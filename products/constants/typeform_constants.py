"""
### These fields should be set in the "Block References" section
### in settings on each new typeform that gets created
----- REQUIRED -----
work_interests (work_type)
zip_code (postal_code)
phone_number (phone)
f_name (first_name)
l_name (last_name)
email_address (email)
current_state (state)
current_city (city)

----- MISC -----
job_title
career_satisfaction
work_values
employment_status
hobbies_interests
start_time
full_part_time
21_or_older

----- TRUCKING SPECIFIC -----
current_cdl
license_types
driving_interests
trailer_experience
hazmat_endorsement
moving_violations
preventable_accidents
dui
"""

START_TIME = 'start_time'
WORK_TYPE = 'work_type'
WORK_VALUES = 'work_values'
EMPLOYMENT_STATUS = 'employment_status'
CAREER_SATISFACTION = 'career_satisfaction'
FULL_PART_TIME = 'full_part_time'

CURRENT_CDL = 'current_cdl'
LICENSE_TYPES = 'license_types'
DRIVING_INTERESTS = 'driving_interests'
TRAILER_EXPERIENCE = 'trailer_experience'
HAZMAT_ENDORSEMENT = 'hazmat_endorsement'
DUI = 'dui'


TYPEFORM_QUESTION_MAPPING = {
    'f_name': 'first_name',
    'l_name': 'last_name',
    'email_address': 'email',
    'phone_number': 'phone',
    'zip_code': 'postal_code',
    'current_city': 'city',
    'current_state': 'state',
    'work_interests': 'work_type'
}

CHOICE_FIELD_MAPPINGS = {

    WORK_TYPE: {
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
    WORK_VALUES: {
        'Competitive Pay': 'pay',
        'Benefits (insurance, 401k, etc)': 'benefits',
        'Paid time off': 'paid_time_off',
        'Culture': 'culture',
        'Growth opportunities': 'growth',
        'Working with a Team': 'team',
        'Working Individually': 'individual'
    },
    EMPLOYMENT_STATUS: {
        'Job Seeking': 'job_seeking',
        'In School': 'student',
        'Retired': 'retired',
        'Caregiver': 'caregiver',
        'Unemployed': 'unemployed',
        'Employed': 'employed'
    },
    START_TIME: {
        'Now': 'now',
        'Within 1 month': 'less_than_1_month',
        '1-3 months': '1_to_3_months',
        '3-6 months': '3_to_6_months',
        '6+ months': 'more_than_6_months'
    },
    FULL_PART_TIME: {
        'Full Time': 'full_time',
        'Part Time': 'part_time'
    },
    # TRUCKING SPECIFIC
    # CURRENT_CDL: {
    #     'Yes': True,
    #     'No': False
    # },
    LICENSE_TYPES: {
        'Class A': 'class_a',
        'Class B': 'class_b',
        'Class C': 'class_c',
    },
    DRIVING_INTERESTS: {
        'Company Driver': 'company_driver',
        'Lease Purchase': 'lease_purchase',
        'Owner Operator': 'owner_operator',
        'Team': 'team'
    },
    TRAILER_EXPERIENCE: {
        'Auto Hauling': 'auto_hauling',
        'Double/Triples': 'double_triples',
        'Drop Deck': 'drop_deck',
        'Dry Van': 'dry_van',
        'Flatbed': 'flatbed',
        'HHG': 'hhg',
        'Reefer': 'reefer',
        'Specialized': 'specialized',
        'Tanker': 'tanker',
        'None': None,
        'Other': 'other',
    },
    # HAZMAT_ENDORSEMENT: {
    #     'Yes': True,
    #     'No': False
    # },
    # DUI: {
    #     'Yes': True,
    #     'No': False
    # },
}

# EMPLOYMENT_CHOICES = (
#     ('job_seeking', 'Job Seeking'),
#     ('student', 'Student'),
#     ('retired', 'Retired'),
#     ('caregiver', 'Caregiver'),
#     ('unemployed', 'Unemployed'),
#     ('employed', 'Employed')
# )
#
# WORK_VALUES = (
#     ('pay', 'Pay'),
#     ('benefits', 'Benefits'),
#     ('paid_time_off', 'Paid Time Off'),
#     ('culture', 'Culture'),
#     ('growth', 'Growth'),
#     ('team', 'Working with a team'),
#     ('individual', 'Working on your own'),
#     ('other', 'Other'),
# )
#
# START_TIME = (
#     ('now', 'Now'),
#     ('less_than_1_month', 'Less than one month'),
#     ('1_to_3_months', 'One to three months'),
#     ('3_to_6_months', 'Three to six months'),
#     ('more_than_6_months', 'More than six months'),
# )

EXAMPLE_TYPEFORM_REQUEST = {
    "event_id": "01FPXCQA06PNGGG7GXR77AVAEN",
    "event_type": "form_response",
    "form_response": {
        "form_id": "q6FtPG8j",
        "token": "01FPXCQA06PNGGG7GXR77AVAEN",
        "landed_at": "2021-12-14T21:14:09Z",
        "submitted_at": "2021-12-14T21:14:09Z",
        "hidden": {
            "address": "hidden_value",
            "area_of_interest": "hidden_value",
            "campaign": "hidden_value",
            "city": "hidden_value",
            "education_level": "hidden_value",
            "email": "hidden_value",
            "first_name": "hidden_value",
            "gender": "hidden_value",
            "hs_grad_year": "hidden_value",
            "ip_address": "hidden_value",
            "last_name": "hidden_value",
            "phone": "hidden_value",
            "postal_code": "hidden_value",
            "siteflavor": "hidden_value",
            "state": "hidden_value",
            "vertical": "hidden_value",
            "work_type": "hidden_value"
        },
        "definition": {
            "id": "q6FtPG8j",
            "title": "Driver Career Partner Path",
            "fields": [
                {
                    "id": "lMtP0hVBSqkZ",
                    "title": "Do you have a CDL?",
                    "type": "yes_no",
                    "ref": "current_cdl",
                    "properties": {}
                },
                {
                    "id": "tTQUZOV6zJMN",
                    "title": "What license types do you have?",
                    "type": "multiple_choice",
                    "allow_multiple_selections": True,
                    "ref": "license_types",
                    "properties": {},
                    "choices": [
                        {
                            "id": "0r3XvbHaE0IF",
                            "label": "Class A"
                        },
                        {
                            "id": "mHfpML692Jwj",
                            "label": "Class B"
                        },
                        {
                            "id": "jCCw0zIcrsF6",
                            "label": "Class C"
                        }
                    ]
                },
                {
                    "id": "pGxd5fiPOB6U",
                    "title": "What type of driving work are you interested in?",
                    "type": "multiple_choice",
                    "allow_multiple_selections": True,
                    "ref": "driving_interests",
                    "properties": {},
                    "choices": [
                        {
                            "id": "qgUKMbl29R9d",
                            "label": "Company Driver"
                        },
                        {
                            "id": "ii3Y7IObqp9Y",
                            "label": "Lease Purchase"
                        },
                        {
                            "id": "kxGdRldfueNG",
                            "label": "Owner Operator"
                        },
                        {
                            "id": "IFABJFgQCZEQ",
                            "label": "Team"
                        }
                    ]
                },
                {
                    "id": "HPNo1UFwnnBC",
                    "title": "What trailer experience do you have?",
                    "type": "multiple_choice",
                    "allow_multiple_selections": True,
                    "allow_other_choice": True,
                    "ref": "trailer_experience",
                    "properties": {},
                    "choices": [
                        {
                            "id": "VRbx9E3J2bib",
                            "label": "Auto Hauling"
                        },
                        {
                            "id": "G4eeGX6B1ogi",
                            "label": "Double/Triples"
                        },
                        {
                            "id": "ObBQLJswtKaD",
                            "label": "Drop Deck"
                        },
                        {
                            "id": "Fp6vAQisqQBL",
                            "label": "Dry Van"
                        },
                        {
                            "id": "2MO6rkZrR2nL",
                            "label": "Flatbed"
                        },
                        {
                            "id": "Y2VpiJ5pmTtX",
                            "label": "HHG"
                        },
                        {
                            "id": "RLN7Z9RHoSfb",
                            "label": "Reefer"
                        },
                        {
                            "id": "NrJ3Dx3uD5DS",
                            "label": "Specialized"
                        },
                        {
                            "id": "vA252go6WrlA",
                            "label": "Tanker"
                        },
                        {
                            "id": "Z4FWHfikNoAH",
                            "label": "None"
                        }
                    ]
                },
                {
                    "id": "ZFUM3MtJwo1w",
                    "title": "Do you have a hazmat endorsement?",
                    "type": "yes_no",
                    "ref": "hazmat_endorsement",
                    "properties": {}
                },
                {
                    "id": "o9mNJbfZZ4i3",
                    "title": "How many moving violations have you had in the past 3 years?",
                    "type": "number",
                    "ref": "moving_violations",
                    "properties": {}
                },
                {
                    "id": "UNeQsifzcBYq",
                    "title": "How many preventable accidents in the past year?",
                    "type": "number",
                    "ref": "preventable_accidents",
                    "properties": {}
                },
                {
                    "id": "bGeOV1SeEvwr",
                    "title": "Have you ever had a DWI/DUI?",
                    "type": "yes_no",
                    "ref": "dui",
                    "properties": {}
                },
                {
                    "id": "SGvBniQuIKiW",
                    "title": "What do you value in a career opportunity?",
                    "type": "multiple_choice",
                    "allow_multiple_selections": True,
                    "allow_other_choice": True,
                    "ref": "work_values",
                    "properties": {},
                    "choices": [
                        {
                            "id": "aVgm9mjrytyZ",
                            "label": "Competitive Pay"
                        },
                        {
                            "id": "AEXNe4C8s7Rc",
                            "label": "Benefits (insurance, 401k, etc)"
                        },
                        {
                            "id": "KayKJBxLYePC",
                            "label": "Paid time off"
                        },
                        {
                            "id": "W1jxjPBFUxPI",
                            "label": "Culture"
                        },
                        {
                            "id": "CKLahrQkBGxs",
                            "label": "Growth opportunities"
                        },
                        {
                            "id": "VMSthaMwP0MA",
                            "label": "Working with a Team"
                        },
                        {
                            "id": "bai3D2HiAQVX",
                            "label": "Working Individually"
                        }
                    ]
                },
                {
                    "id": "2sEIrAPBwfyv",
                    "title": "What is your current employment status?",
                    "type": "multiple_choice",
                    "allow_multiple_selections": True,
                    "ref": "employment_status",
                    "properties": {},
                    "choices": [
                        {
                            "id": "AdqGOweW3lu1",
                            "label": "Job Seeking"
                        },
                        {
                            "id": "QKHejbAW4Ymo",
                            "label": "In School"
                        },
                        {
                            "id": "JyCk4gE8wZCJ",
                            "label": "Retired"
                        },
                        {
                            "id": "ocg8mgUvcYvp",
                            "label": "Caregiver"
                        },
                        {
                            "id": "fmlGDs9yXglm",
                            "label": "Unemployed"
                        },
                        {
                            "id": "tWHog2i48wiT",
                            "label": "Employed"
                        }
                    ]
                },
                {
                    "id": "Dofw5qVx7gCt",
                    "title": "Are you 21 years of age or older?",
                    "type": "yes_no",
                    "ref": "21_or_older",
                    "properties": {}
                },
                {
                    "id": "yNKWUJSkTIi5",
                    "title": "What's your first name?",
                    "type": "short_text",
                    "ref": "f_name",
                    "properties": {}
                },
                {
                    "id": "qvPp8UDRhzkQ",
                    "title": "Tell us about your passion, {{field:f_name}}\nWhat motivates you?\nWhat are your hobbies/interests?",
                    "type": "long_text",
                    "ref": "hobbies_interests",
                    "properties": {}
                },
                {
                    "id": "DiX1Gvs2nf6T",
                    "title": "If presented with the ideal career opportunity, \nhow soon would you like to start working? ",
                    "type": "multiple_choice",
                    "ref": "start_time",
                    "properties": {},
                    "choices": [
                        {
                            "id": "VAtbpgGssQVy",
                            "label": "Now"
                        },
                        {
                            "id": "jKTU2KgUqcJt",
                            "label": "Within 1 month"
                        },
                        {
                            "id": "ec4Nx8QycqE6",
                            "label": "1-3 months"
                        },
                        {
                            "id": "AN1IFHAmtObT",
                            "label": "3-6 months"
                        },
                        {
                            "id": "s1TaT5lwgPdq",
                            "label": "6+ months"
                        }
                    ]
                },
                {
                    "id": "cVCzFl8jr8Ma",
                    "title": "What's your last name, {{field:f_name}}?",
                    "type": "short_text",
                    "ref": "l_name",
                    "properties": {}
                },
                {
                    "id": "NyCnCz9KtvZ3",
                    "title": "What state are you located in?",
                    "type": "dropdown",
                    "ref": "current_state",
                    "properties": {}
                },
                {
                    "id": "UhaoIU9x5lj3",
                    "title": "What city are you located in?",
                    "type": "short_text",
                    "ref": "current_city",
                    "properties": {}
                },
                {
                    "id": "D7AxdLRVGVEL",
                    "title": "What's your 5 digit zip code?",
                    "type": "short_text",
                    "ref": "zip_code",
                    "properties": {}
                },
                {
                    "id": "yB33BVieSfso",
                    "title": "Whats the best email to reach you at?",
                    "type": "email",
                    "ref": "email_address",
                    "properties": {}
                },
                {
                    "id": "qtIZL3tiZ79H",
                    "title": "What's the best phone number to reach you at, {{field:f_name}}? ",
                    "type": "phone_number",
                    "ref": "phone_number",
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
                "hs_grad_year",
                "ip_address",
                "vertical"
            ]
        },
        "answers": [
            {
                "type": "boolean",
                "boolean": True,
                "field": {
                    "id": "lMtP0hVBSqkZ",
                    "type": "yes_no",
                    "ref": "current_cdl"
                }
            },
            {
                "type": "choices",
                "choices": {
                    "labels": [
                        "Class A",
                        "Class B",
                        "Class C"
                    ]
                },
                "field": {
                    "id": "tTQUZOV6zJMN",
                    "type": "multiple_choice",
                    "ref": "license_types"
                }
            },
            {
                "type": "choices",
                "choices": {
                    "labels": [
                        "Company Driver"
                    ]
                },
                "field": {
                    "id": "pGxd5fiPOB6U",
                    "type": "multiple_choice",
                    "ref": "driving_interests"
                }
            },
            {
                "type": "choices",
                "choices": {
                    "labels": [
                        "Flatbed"
                    ]
                },
                "field": {
                    "id": "HPNo1UFwnnBC",
                    "type": "multiple_choice",
                    "ref": "trailer_experience"
                }
            },
            {
                "type": "boolean",
                "boolean": True,
                "field": {
                    "id": "ZFUM3MtJwo1w",
                    "type": "yes_no",
                    "ref": "hazmat_endorsement"
                }
            },
            {
                "type": "number",
                "number": 42,
                "field": {
                    "id": "o9mNJbfZZ4i3",
                    "type": "number",
                    "ref": "moving_violations"
                }
            },
            {
                "type": "number",
                "number": 42,
                "field": {
                    "id": "UNeQsifzcBYq",
                    "type": "number",
                    "ref": "preventable_accidents"
                }
            },
            {
                "type": "boolean",
                "boolean": True,
                "field": {
                    "id": "bGeOV1SeEvwr",
                    "type": "yes_no",
                    "ref": "dui"
                }
            },
            {
                "type": "choices",
                "choices": {
                    "labels": [
                        "Competitive Pay"
                    ]
                },
                "field": {
                    "id": "SGvBniQuIKiW",
                    "type": "multiple_choice",
                    "ref": "work_values"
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
                    "id": "2sEIrAPBwfyv",
                    "type": "multiple_choice",
                    "ref": "employment_status"
                }
            },
            {
                "type": "boolean",
                "boolean": True,
                "field": {
                    "id": "Dofw5qVx7gCt",
                    "type": "yes_no",
                    "ref": "21_or_older"
                }
            },
            {
                "type": "text",
                "text": "Lorem ipsum dolor",
                "field": {
                    "id": "yNKWUJSkTIi5",
                    "type": "short_text",
                    "ref": "f_name"
                }
            },
            {
                "type": "text",
                "text": "Lorem ipsum dolor",
                "field": {
                    "id": "qvPp8UDRhzkQ",
                    "type": "long_text",
                    "ref": "hobbies_interests"
                }
            },
            {
                "type": "choice",
                "choice": {
                    "label": "Now"
                },
                "field": {
                    "id": "DiX1Gvs2nf6T",
                    "type": "multiple_choice",
                    "ref": "start_time"
                }
            },
            {
                "type": "text",
                "text": "Lorem ipsum dolor",
                "field": {
                    "id": "cVCzFl8jr8Ma",
                    "type": "short_text",
                    "ref": "l_name"
                }
            },
            {
                "type": "choice",
                "choice": {
                    "label": "ut"
                },
                "field": {
                    "id": "NyCnCz9KtvZ3",
                    "type": "dropdown",
                    "ref": "current_state"
                }
            },
            {
                "type": "text",
                "text": "salt lake city",
                "field": {
                    "id": "UhaoIU9x5lj3",
                    "type": "short_text",
                    "ref": "current_city"
                }
            },
            {
                "type": "text",
                "text": "84102",
                "field": {
                    "id": "D7AxdLRVGVEL",
                    "type": "short_text",
                    "ref": "zip_code"
                }
            },
            {
                "type": "email",
                "email": "an_account@example.com",
                "field": {
                    "id": "yB33BVieSfso",
                    "type": "email",
                    "ref": "email_address"
                }
            },
            {
                "type": "phone_number",
                "phone_number": "+34123456789",
                "field": {
                    "id": "qtIZL3tiZ79H",
                    "type": "phone_number",
                    "ref": "phone_number"
                }
            }
        ]
    }
}
