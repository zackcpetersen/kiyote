TYPEFORM_QUESTION_MAPPING = {
    # '': 'campaign',
    # '': 'vertical',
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
