import datetime

NAME_REGEX = r"^[a-zA-Z]+(([\\'\\,\\.\\-][a-zA-Z])?[a-zA-Z' ']*)*$"
PHONE_REGEX = r'^1?(?:\(\d{3}\)|\d{3}-?)\d{3}-?\d{4}$'
ADDRESS_REGEX = r'^(\d+) ?([A-Za-z](?= ))? (.*?) ([^ ]+?) ?((?<= )\d*)?$'
NAME_MESSAGE = "Please enter your name without symbols (such as '.')"
PHONE_MESSAGE = 'Enter a valid phone number in the following format 1231231234'
ADDRESS_MESSAGE = 'Enter a valid address in the following formats: 123 Test Ln, 123 W 200 N, 123 Test Ln Apt/Ste 204'


HS_GRAD_YEAR_CHOICES = tuple([(date, date) for date in reversed(
    range(1930, datetime.date.today().year + 5))])

EDUCATION_LEVEL = (
    ('no_hs_diploma', 'No HS Diploma/GED'),
    ('hs_current', 'Currently In High School'),
    ('ged', 'GED'),
    ('hs_grad', 'High School Graduate'),
    ('some_college', 'Some College Credits'),
    ('associates', 'College Associates'),
    ('bachelors', 'College Bachelors'),
    ('masters', 'College Masters'),
    ('doctoral', 'College Doctoral'),
    ('certificate', 'Certificate of Completion')
)

AREAS_OF_INTEREST = (
    ('1', 'Arts'),
    ('2', 'Business & Management'),
    ('3', 'Computers & Technology'),
    ('4', 'Criminal Justice & Legal'),
    ('5', 'Culinary'),
    ('6', 'Education & Teaching'),
    ('7', 'Hospitality, Tourism & Travel'),
    ('8', 'Liberal Arts'),
    ('9', 'Nursing & Healthcare'),
    ('10', 'Psychology & Human Services'),
    ('11', 'Religion'),
    ('12', 'Science, Math & Engineering'),
    ('13', 'Trades & Vocational Education')
)

DEGREE_LEVEL = (
    ('certificate', 'Certificate'),
    ('associates', 'Associates'),
    ('diploma', 'Diploma'),
    ('bachelors', 'Bachelors'),
    ('masters', 'Masters'),
    ('doctorate', 'Doctorate'),
    ('graduate_certificate', 'Graduate Certificate'),
    ('unknown', 'Unknown'),
)

GENDER = (
    ('F', 'F'),
    ('M', 'M')
)

LEARNING_LOCATION_PREFERENCE = (
    ('classroom', 'Classroom'),
    ('online', 'Online'),
    ('both', 'Classroom or Online')
)

START_DATE = (
    ('less_than_1_month', 'Less than one month'),
    ('1_to_3_months', 'One to three months'),
    ('3_to_6_months', 'Three to six months'),
    ('6_to_12_months', 'Six to twelve months'),
    ('12_to_24_months', 'Twelve to twenty-four months'),
    ('more_than_24_months', 'More than twenty-four months')
)

HOW_LIKELY_TO_ENROLL = (
    ('very_likely', 'Very likely'),
    ('somewhat_likely', 'Somewhat likely'),
    ('not_likely', 'Not likely'),
    ('unknown', 'Unknown')
)
