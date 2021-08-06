# TODO these will be static_params or form fields on the contract
LEAD_CURRENT_ADDITIONAL_PARAMS = {
    "searchtype": "WEB",
    "traffic_category": "Education",
    "internet": "Yes",
    "phone2": "",
    "street2": "",
    "military_branch": "",
    "military_relationship": "",
    "callcenter_agent": "",
    "callcenter_brand": "",
    "callcenter_callid": "",
    "callcenter_sessionid": ""
}

LEAD_CURRENT_STATIC_FIELDS = ['accesskey', 'search_identifier',
                              'search_result_identifier',
                              'search_result_set_identifier', 'answers']

LEAD_CURRENT_FIELD_MAPPINGS = {
    "first_name": "firstname",
    "last_name": "lastname",
    "address": "street1",
    "city": "city",
    "state": "state",
    "postal_code": "zip",
    "email": "email",
    "phone": "phone1",
    "hs_grad_year": "hsgradyr",
    "education_level": "edulevel",
    "start_date": "timeframe_months",
    "area_of_interest": "areas_of_interest",
    "military_status": "military_status",
    "gender": "gender",
    "birthdate": "dob",
    "referrer_url": "search_url",
    "ip_address": "ipaddress",
    "leadidtoken": "uleadid",
    "adid": "adid",
    "sub_campaign": "sub_campaign",
    "sub_campaign2": "sub_campaign2",
    "xxTrustedFormToken": "trustedform_token",
    "xxTrustedFormCertUrl": "trustedform_url",
    "generic_token": "trackingtoken",
    "source_url": "traffic_url"
}

# If multiple mappings need to be made, make the value a list of necessary keys.
LEAD_CURRENT_FORMATTED_FIELD_MAPPINGS = {
    "accesskey": "accesskey",
    "firstname": "prospect-firstname",
    "lastname": "prospect-lastname",
    "street1": "prospect-street1",
    "street2": "prospect-street2",
    "city": "prospect-city",
    "state": "prospect-state",
    "zip": "prospect-zip",
    "email": "prospect-email",
    "phone1": "prospect-phone1",
    "phone2": "prospect-phone2",
    "hsgradyr": "prospect-hsgradyr",
    "edulevel": "prospect-edulevel",
    "timeframe_months": "prospect-timeframe_months",
    "areas_of_interest": "search-areas_of_interest",
    "military_status": "prospect-military-status",
    "gender": "prospect-gender",
    "dob": "prospect-dob",
    "search_url": "search-website-search_url",
    "traffic_url": "search-traffic_url",
    "traffic_creative": "search-traffic_creative",
    "ipaddress": "prospect-ipaddress",
    "uleadid": ["search-uleadid", "search-traffic_leadid_token"],
    "trackingtoken": "search-trackingtoken",
    "sub_campaign": "sub_campaign",
    "sub_campaign2": "sub_campaign2",
    "searchtype": "search-searchtype",
    "traffic_category": "search-traffic_category",
    "internet": "prospect-internet",
    "military_branch": "prospect-military-branch",
    "military_relationship": "prospect-military-relationship",
    "callcenter_agent": "search-callcenter-agent",
    "callcenter_brand": "search-callcenter-brand",
    "callcenter_callid": "search-callcenter-callid",
    "callcenter_sessionid": "search-callcenter-sessionid",
    "trustedform_token": ["search-trustedform_token",
                          "search-traffic_trustedform_token"],
    "trustedform_url": "search-trustedform_url"
}

LEAD_CURRENT_AREA_OF_INTEREST_MAPPINGS = {
    "1": ["Art & Design", "Culinary"],
    "2": ["Business", "Hospitality", "Entertainment"],
    "3": ["Computers & Technology", "Science & Engineering"],
    "4": ["Criminal Justice", "Legal & Paralegal"],
    "5": ["Culinary", "Art & Design"],
    "6": ["Education & Teaching", "Trade & Vo-Tech"],
    "7": ["Hospitality", "Entertainment", "Business"],
    "8": ["Liberal Arts", "Language", "Culinary"],
    "9": ["Nursing", "Health & Wellness", "Massage And Physical Therapy"],
    "10": ["Psychology And Counseling", "Health & Wellness"],
    "11": ["Religious Studies", "Trade & Vo-Tech", "Health & Wellness"],
    "12": ["Science & Engineering", "Computers & Technology"],
    "13": ["Trade & Vo-Tech", "Massage And Physical Therapy", "Culinary"]
}

LEAD_CURRENT_EDUCATION_LEVEL_MAPPINGS = {
    "no_hs_diploma": "No High School Diploma or GED",
    "hs_current": "No High School Diploma or GED",
    "hs_grad": "High School Diploma",
    "ged": "GED",
    "some_college": "Some College 1-10 Credits",
    "certificate": "Some College 11-30 Credits",
    "associates": "Associates",
    "bachelors": "Bachelors",
    "masters": "Masters",
    "doctoral": "Doctoral",
}

LEAD_CURRENT_MILITARY_STATUS_MAPPINGS = {
    True: "Yes",
    False: "No",
}

LEAD_CURRENT_START_DATE_MAPPINGS = {
    "less_than_1_month": 1,
    "1_to_3_months": 3,
    "3_to_6_months": 6,
    "6_to_12_months": 9,
    "12_to_24_months": 16,
    "more_than_24_months": 24,
}