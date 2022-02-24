STATUS_ACTIVE = 'active'
STATUS_PAUSED = 'paused'
STATUS_ARCHIVED = 'archived'
STATUS_TERMINATED = 'terminated'
STATUS_TESTING = 'testing'

MOCK_PREPROCESSOR_RESPONSE = {"test": "data"}

CONTRACT_STATUS_CHOICES = (
    (STATUS_ACTIVE, 'Active'),
    (STATUS_PAUSED, 'Paused'),
    (STATUS_ARCHIVED, 'Archived'),
    (STATUS_TERMINATED, 'Terminated'),
    (STATUS_TESTING, 'Testing')
)

VERTICAL_EDUCATION = 'education'
VERTICAL_EMPLOYMENT = 'employment'
VERTICAL_CHOICES = (
    (VERTICAL_EDUCATION, 'Education'),
    (VERTICAL_EMPLOYMENT, 'Employment')
)

VERTICAL_SEARCH_FORMS = {
    VERTICAL_EDUCATION: 'SearchEducationForm',
    VERTICAL_EMPLOYMENT: 'SearchEmploymentForm'
}

VERTICAL_OFFER_WHY_FORMS = {
    VERTICAL_EDUCATION: 'EducationOfferWhyForm',
    VERTICAL_EMPLOYMENT: 'EmploymentOfferWhyForm',
}
