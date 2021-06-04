LEADHOOP_API_V1 = 'v1'
LEADHOOP_API_V2 = 'v2'
LEADHOOP_API_VERSIONS = (
    (LEADHOOP_API_V1, 'V1'),
    (LEADHOOP_API_V2, 'V2')
)

LEADHOOP_MAPPINGS = {
    'email': 'lead[email]',
    'first_name': 'lead[firstname]',
    'last_name': 'lead[lastname]',
    'phone': 'lead[phone1]',
    'address': 'lead_address[address]',
    'postal_code': 'lead_address[zip]',
    'city': 'lead_address[city]',
    'state': 'lead_address[state]',
    'education_level': 'lead_education[education_level_id]',
    'is_registered_nurse': 'lead_background[rn_license]',
    'hs_grad_year': 'lead_education[grad_year]',
    'birthdate': 'lead[dob]',
    'gender': 'lead[gender]',
    'military_status': 'lead_background[military_type]',
    'learning_location_preference': 'lead_education[school_type]',
    'citizenship': 'lead_background[us_citizen]',
    'start_date': 'lead_education[start_date]',
    'how_likely_to_enroll': 'lead_education[level_interest]',
    'xxTrustedFormToken': 'lead[service_trusted_form]',
    'optin_leadid': 'lead[service_leadid]',
    'area_of_interest': 'lead_education[area_of_studies][]',
    'age': 'lead[age]',
    'signup_url': 'lead[signup_url]',
    'ip_address': 'lead[ip]',
    'campaign': 'subid',
}

LEADHOOP_EDUCATION_LEVEL_MAPPINGS = {
    "no_hs_diploma": "1",
    "hs_current": "1",
    "High School Graduate": "2",
    "ged": "3",
    "some_college": "4",
    "certificate": "4",
    "associates": "7",
    "bachelors": "8",
    "masters": "9",
    "doctoral": "10",
}

LEADHOOP_V1_AREA_OF_INTEREST_MAPPINGS = {
    "1": "13",
    "2": "14",
    "3": "15",
    "4": "19",
    "5": "13",
    "6": "16",
    "7": "14",
    "8": "20",
    "9": "21",
    "10": "23",
    "11": "20",
    "12": "22",
    "13": "24"
}

LEADHOOP_V1_MILITARY_STATUS_MAPPINGS = {
    True: "77",
    False: "71",
}

LEADHOOP_V1_LEARNING_LOCATION_PREFERENCE_MAPPINGS = {
    "classroom": "2",
    "online": "1",
    "both": "3",
}

LEADHOOP_V1_CITIZENSHIP_MAPPINGS = {
    True: "97",
    False: "98",
}

LEADHOOP_V1_START_DATE_MAPPINGS = {
    "less_than_1_month": "65",
    "1_to_3_months": "66",
    "3_to_6_months": "67",
    "6_to_12_months": "68",
    "12_to_24_months": "69",
    "more_than_24_months": "69",
}

LEADHOOP_V1_HOW_LIKELY_MAPPINGS = {
    "very_likely": "49",
    "somewhat_likely": "46",
    "not_likely": "43",
    "unknown": "40",
}

LEADHOOP_V1_REGISTERED_NURSE_MAPPINGS = {
    True: 103,
    False: 104
}

LEADHOOP_HOW_LIKELY_MAPPINGS = {
    "very_likely": '47',
    "somewhat_likely": '45',
    "not_likely": '43',
    "unknown": '41',
}

LEADHOOP_CITIZENSHIP_MAPPINGS = {
    True: "80",
    False: "81",
}

LEADHOOP_AREA_OF_INTEREST_MAPPINGS = {
    "1": "1",
    "2": "2",
    "3": "3",
    "4": "7",
    "5": "12",
    "6": "4",
    "7": "11",
    "8": "8",
    "9": "6",
    "10": "11",
    "11": "12",
    "12": ["5", "10"],
    "13": "12"
}

LEADHOOP_START_DATE_MAPPINGS = {
    "less_than_1_month": "48",
    "1_to_3_months": "49",
    "3_to_6_months": "50",
    "6_to_12_months": "51",
    "12_to_24_months": "52",
    "more_than_24_months": "53",
}

LEADHOOP_MILITARY_STATUS_MAPPINGS = {
    True: "55",
    False: "54",
}

LEADHOOP_REGISTERED_NURSE_MAPPINGS = {
    True: 86,
    False: 87
}
