EDUCATION = 'education'
MORTGAGE = 'mortgage'
SOLAR = 'solar'
HOME_IMPROVEMENT = 'home_improvement'
VERTICAL_CHOICES = (
    (EDUCATION, 'Education'),
    (MORTGAGE, 'Mortgage'),
    (SOLAR, 'Solar'),
    (HOME_IMPROVEMENT, 'Home Improvement'),
)

PHONE_HOME = 'home'
PHONE_WORK = 'work'
PHONE_MOBILE = 'mobile'
PHONE_FAX = 'fax'
PHONE_TYPE_CHOICES = (
    (PHONE_HOME, 'Home'),
    (PHONE_WORK, 'Work'),
    (PHONE_MOBILE, 'Mobile'),
    (PHONE_FAX, 'Fax'),
)

BRAND_LOGO_MEDIUM_NAME = 'medium'
BRAND_LOGO_MEDIUM_SCALE = 0.5
BRAND_LOGO_SMALL_NAME = 'small'
BRAND_LOGO_SMALL_SCALE = 0.25
BRAND_LOGO_SCALES = (
    (BRAND_LOGO_MEDIUM_NAME, BRAND_LOGO_MEDIUM_SCALE),
    (BRAND_LOGO_SMALL_NAME, BRAND_LOGO_SMALL_SCALE),
)
