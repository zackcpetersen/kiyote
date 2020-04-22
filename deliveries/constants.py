response = {
    "data": {
        "errors": {
            "fields": [],
            "system": []
        },
        "inline_scrub": False,
        "lead_id": 3242393,
        "lead_info": {
            "address": "123 C Street",
            "adid": "2-C-817FG7F42W",
            "campaign": "gains-gone",
            "city": "SLC",
            "education_level": "ged",
            "email": "6942040420@yahoo.com",
            "first_name": "suash",
            "hs_grad_year": 2009,
            "last_name": "youregay",
            "military_status": "No U.S. Military Affiliation",
            "offer": 2,
            "offer_id": 262913,
            "phone": "8016547894",
            "postal_code": "93561",
            "state": "CA"
        },
        "responses": []
    },
    "success": True
}

response_data = response.get('data')
response_success = response.get('success')
#
# lead_data = {
#     'first_name': 'mr all',
#     'last_name': 'the gains',
#     'email': '6942040420@yahoo.com',
#     'address': '123 C Street',
#     'city': 'SLC',
#     'state': 'CA',
#     'postal_code': '93561',
#     'phone': '8016547894',
#     'hs_grad_year': 2009,
#     'military_status': 'No U.S. Military Affiliation',
#     'offer': 2,
#     'campaign': 'gains-gone',
#     'adid': '2-C-817FG7F42W',
#     'education_level': 'ged',
#     'offer_id': 262913
# }
