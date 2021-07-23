from collections import OrderedDict

astoria_search_response = {
   'search': {
      'id': 6985718,
      'offers': [
         {
            'id': 121,
            'name': 'Berkeley College',
            'short_description': None,
            'description': None,
            'logo_url': 'https: //images.matchmaximizer.com/logos/berkeley-logo.png',
            'offer_type': 'external-shared',
            'payout': '12.0',
            'is_warm_transfer': False,
            'campuses': [
               {
                  'id': 3123,
                  'name': 'Berkeley College Online',
                  'school_type': 'Online',
                  'programs': [
                     {
                        'id': 206944,
                        'name': 'AAS, Bus Admin-Accounting',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206945,
                        'name': 'AAS, Bus Admin-Management',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206946,
                        'name': 'AAS, Fashion Merchandising & Management',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206947,
                        'name': 'AAS, Financial Services',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206948,
                        'name': 'AAS, Interior Design',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206949,
                        'name': 'AAS, International Business',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206950,
                        'name': 'AAS, Justice Studies - Criminal Justice',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206951,
                        'name': 'AAS, Legal Studies',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206952,
                        'name': 'AAS, Marketing Communications',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206953,
                        'name': 'AS, International Business',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206954,
                        'name': 'BBA, Accounting',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206955,
                        'name': 'BBA, Bus Admin-Management',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206956,
                        'name': 'BBA, Fashion Merchandising & Management',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206957,
                        'name': 'BBA, Financial Services',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206958,
                        'name': 'BBA, General Business',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206959,
                        'name': 'BBA, Health Services Management',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206960,
                        'name': 'BBA, International Business',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206961,
                        'name': 'BBA, Marketing Communications',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206962,
                        'name': 'BFA, Interior Design',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206963,
                        'name': 'BS, Business Data Science',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206964,
                        'name': 'BS, Justice Studies - Criminal Justice',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206965,
                        'name': 'BS, Legal Studies',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206966,
                        'name': 'Certificate in Interior Design',
                        'degree_name': 'Associate of Applied Science'
                     },
                     {
                        'id': 206967,
                        'name': 'Online Paralegal Certificate',
                        'degree_name': 'Associate of Applied Science'
                     }
                  ]
               }
            ],
            'form_fields': [
               {
                  'id': 111971660,
                  'label_text': 'Program of Interest',
                  'name': 'program_id',
                  'form_field_type_name': 'program-dropdown',
                  'post_key': 'lead_education[program_id]',
                  'element_id': None,
                  'sequence': 1,
                  'prefilled_value': None,
                  'required': True,
                  'form_list_items': []
               },
               {
                  'id': 111908360,
                  'label_text': 'Campus',
                  'name': 'campus_id',
                  'form_field_type_name': 'campus-dropdown',
                  'post_key': 'lead_education[campus_id]',
                  'element_id': None,
                  'sequence': 2,
                  'prefilled_value': None,
                  'required': True,
                  'form_list_items': []
               },
               {
                  'id': 111870160,
                  'label_text': 'Request Log ID',
                  'name': 'request_log_id',
                  'form_field_type_name': 'hidden-field',
                  'post_key': 'lead_custom_value[request_log_id]',
                  'element_id': None,
                  'sequence': 200,
                  'prefilled_value': '34358533',
                  'required': True,
                  'form_list_items': []
               },
               {
                  'id': 111814220,
                  'label_text': 'school_id',
                  'name': 'school_id',
                  'form_field_type_name': 'hidden-field',
                  'post_key': 'lead_custom_value[school_id]',
                  'element_id': None,
                  'sequence': 200,
                  'prefilled_value': 'BRKYQSHEG',
                  'required': True,
                  'form_list_items': []
               },
               {
                  'id': 111750740,
                  'label_text': 'lead_tcpa_info_id',
                  'name': 'lead_tcpa_info_id',
                  'form_field_type_name': 'hidden-field',
                  'post_key': 'lead_consent[lead_tcpa_info_id]',
                  'element_id': None,
                  'sequence': 107,
                  'prefilled_value': '51',
                  'required': True,
                  'form_list_items': []
               },
               {
                  'id': 111681100,
                  'label_text': 'search_profile_id',
                  'name': 'search_profile_id',
                  'form_field_type_name': 'hidden-field',
                  'post_key': 'lead_custom_value[search_profile_id]',
                  'element_id': None,
                  'sequence': 200,
                  'prefilled_value': '57781271',
                  'required': True,
                  'form_list_items': []
               },
               {
                  'id': 111631840,
                  'label_text': 'Find out how Berkeley College can help you get started on your new career. By submitting this form, you give Berkeley College express written consent to call, text, and/or e-mail you about its programs or services at the phone number and e-mail address provided, including a wireless number, using direct-dialed, autodialed, and/or pre-recorded telemarketing means. You will receive recurring text messages. Message and data rates may apply. Consent is not required to purchase goods or services. For more information about Berkeley College\u2019s Privacy Policy and SMS Terms and Conditions, please visit berkeleycollege.edu/privacy. You may call Berkeley College directly at 800-446-5400.',
                  'name': 'tcpa_consent',
                  'form_field_type_name': 'checkbox',
                  'post_key': 'lead_consent[tcpa_consent]',
                  'element_id': None,
                  'sequence': 500,
                  'prefilled_value': None,
                  'required': True,
                  'form_list_items': [
                     {
                        'display': 'Find out how Berkeley College can help you get started on your new career. By submitting this form, you give Berkeley College express written consent to call, text, and/or e-mail you about its programs or services at the phone number and e-mail address provided, including a wireless number, using direct-dialed, autodialed, and/or pre-recorded telemarketing means. You will receive recurring text messages. Message and data rates may apply. Consent is not required to purchase goods or services. For more information about Berkeley College\u2019s Privacy Policy and SMS Terms and Conditions, please visit berkeleycollege.edu/privacy. You may call Berkeley College directly at 800-446-5400.',
                        'value': 'True'
                     }
                  ]
               },
               {
                  'id': 114341020,
                  'label_text': 'Displayed Offer Id',
                  'name': 'displayed_offer_id',
                  'form_field_type_name': 'hidden-field',
                  'post_key': 'lead_custom_value[displayed_offer_id]',
                  'element_id': None,
                  'sequence': 100,
                  'prefilled_value': '1168255',
                  'required': True,
                  'form_list_items': []
               }
            ]
         }
      ]
   }
}

standardized_response = {'id': 6985718, 'offers': [OrderedDict([
    ('id', 121),
    ('name', 'Berkeley College'),
    ('short_description', None),
    ('website', None),
    ('product_groups', [OrderedDict([
        ('id', 3123),
        ('name', 'Berkeley College Online'),
        ('short_description', None),
        ('is_online', False),
        ('address1', None),
        ('address2', None),
        ('city', None),
        ('state', None),
        ('postal_code', None),
        ('phone_type', None),
        ('phone_number', None),
        ('phone_extension', None),
        ('description', None),
        ('products', [
            {
                'id': 206944,
                'name': 'AAS, Bus Admin-Accounting',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '4562951631540767008',
                },
            {
                'id': 206945,
                'name': 'AAS, Bus Admin-Management',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '8170717823590294204',
                },
            {
                'id': 206946,
                'name': 'AAS, Fashion Merchandising & Management',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '9149572542525215910',
                },
            {
                'id': 206947,
                'name': 'AAS, Financial Services',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '4101730879956855556',
                },
            {
                'id': 206948,
                'name': 'AAS, Interior Design',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '994766417051547476',
                },
            {
                'id': 206949,
                'name': 'AAS, International Business',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '4945839065411143605',
                },
            {
                'id': 206950,
                'name': 'AAS, Justice Studies - Criminal Justice',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '8098420050907747165',
                },
            {
                'id': 206951,
                'name': 'AAS, Legal Studies',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '6630661771103957655',
                },
            {
                'id': 206952,
                'name': 'AAS, Marketing Communications',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '3103095351806608406',
                },
            {
                'id': 206953,
                'name': 'AS, International Business',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '6757878595368547759',
                },
            {
                'id': 206954,
                'name': 'BBA, Accounting',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '1889664341301259703',
                },
            {
                'id': 206955,
                'name': 'BBA, Bus Admin-Management',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '4490761781039252888',
                },
            {
                'id': 206956,
                'name': 'BBA, Fashion Merchandising & Management',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '1614719236936906742',
                },
            {
                'id': 206957,
                'name': 'BBA, Financial Services',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '7849658011228639387',
                },
            {
                'id': 206958,
                'name': 'BBA, General Business',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '6159661750493509656',
                },
            {
                'id': 206959,
                'name': 'BBA, Health Services Management',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '1761550370593186989',
                },
            {
                'id': 206960,
                'name': 'BBA, International Business',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '1197682775320596719',
                },
            {
                'id': 206961,
                'name': 'BBA, Marketing Communications',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '5450999791365890024',
                },
            {
                'id': 206962,
                'name': 'BFA, Interior Design',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '4203955184154263528',
                },
            {
                'id': 206963,
                'name': 'BS, Business Data Science',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '5122372714994711167',
                },
            {
                'id': 206964,
                'name': 'BS, Justice Studies - Criminal Justice',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '1216518336331318111',
                },
            {
                'id': 206965,
                'name': 'BS, Legal Studies',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '3526372220027096401',
                },
            {
                'id': 206966,
                'name': 'Certificate in Interior Design',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '6495101884709719338',
                },
            {
                'id': 206967,
                'name': 'Online Paralegal Certificate',
                'short_description': 'Associate of Applied Science',
                'area_of_interest': None,
                'degree_level': None,
                'description': None,
                'offer_hash': '102358318690687073',
                },
            ]),
        ])]),
    ('custom_questions', [
        OrderedDict([
            ('id', 111971660),
            ('type', 'program-dropdown'),
            ('mapping', 'lead_education[program_id]'),
            ('label', 'Program of Interest'),
            ('order', 1),
            ('required', True),
            ('options', []),
            ]),
        OrderedDict([
            ('id', 111908360),
            ('type', 'campus-dropdown'),
            ('mapping', 'lead_education[campus_id]'),
            ('label', 'Campus'),
            ('order', 2),
            ('required', True),
            ('options', []),
            ]),
        OrderedDict([
            ('id', 111870160),
            ('type', 'hidden-field'),
            ('mapping', 'lead_custom_value[request_log_id]'),
            ('label', 'Request Log ID'),
            ('order', 200),
            ('required', True),
            ('options', []),
            ]),
        OrderedDict([
            ('id', 111814220),
            ('type', 'hidden-field'),
            ('mapping', 'lead_custom_value[school_id]'),
            ('label', 'school_id'),
            ('order', 200),
            ('required', True),
            ('options', []),
            ]),
        OrderedDict([
            ('id', 111750740),
            ('type', 'hidden-field'),
            ('mapping', 'lead_consent[lead_tcpa_info_id]'),
            ('label', 'lead_tcpa_info_id'),
            ('order', 107),
            ('required', True),
            ('options', []),
            ]),
        OrderedDict([
            ('id', 111681100),
            ('type', 'hidden-field'),
            ('mapping', 'lead_custom_value[search_profile_id]'),
            ('label', 'search_profile_id'),
            ('order', 200),
            ('required', True),
            ('options', []),
            ]),
        OrderedDict([
            ('id', 111631840),
            ('type', 'checkbox'),
            ('mapping', 'lead_consent[tcpa_consent]'),
            ('label',
             'Find out how Berkeley College can help you get started on your new career. By submitting this form, you give Berkeley College express written consent to call, text, and/or e-mail you about its programs or services at the phone number and e-mail address provided, including a wireless number, using direct-dialed, autodialed, and/or pre-recorded telemarketing means. You will receive recurring text messages. Message and data rates may apply. Consent is not required to purchase goods or services. For more information about Berkeley College\xe2\x80\x99s Privacy Policy and SMS Terms and Conditions, please visit berkeleycollege.edu/privacy. You may call Berkeley College directly at 800-446-5400.'
             ),
            ('order', 500),
            ('required', True),
            ('options', [OrderedDict([('id', None), ('order', None),
             ('label',
             'Find out how Berkeley College can help you get started on your new career. By submitting this form, you give Berkeley College express written consent to call, text, and/or e-mail you about its programs or services at the phone number and e-mail address provided, including a wireless number, using direct-dialed, autodialed, and/or pre-recorded telemarketing means. You will receive recurring text messages. Message and data rates may apply. Consent is not required to purchase goods or services. For more information about Berkeley College\xe2\x80\x99s Privacy Policy and SMS Terms and Conditions, please visit berkeleycollege.edu/privacy. You may call Berkeley College directly at 800-446-5400.'
             ), ('value', 'True')])]),
            ]),
        OrderedDict([
            ('id', 114341020),
            ('type', 'hidden-field'),
            ('mapping', 'lead_custom_value[displayed_offer_id]'),
            ('label', 'Displayed Offer Id'),
            ('order', 100),
            ('required', True),
            ('options', []),
            ]),
        ]),
    ])]}

