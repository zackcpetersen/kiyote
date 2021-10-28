import datetime

NAME_REGEX = r"^[a-zA-Z]+(([\\'\\,\\.\\-][a-zA-Z])?[a-zA-Z' ']*)*$"
PHONE_REGEX = r'^1?(?:\(\d{3}\)|\d{3}-?)\d{3}-?\d{4}$'
ADDRESS_REGEX = r'^(\d+) ?([A-Za-z](?= ))? (.*?) ([^ ]+?) ?((?<= )\d*)?$'
NAME_MESSAGE = "Please enter your name without symbols (such as '.')"
PHONE_MESSAGE = 'Enter a valid phone number in the following format 1231231234'
ADDRESS_MESSAGE = 'Enter a valid address in the following formats: 123 Test Ln, 123 W 200 N, 123 Test Ln Apt/Ste 204'


HS_GRAD_YEAR_CHOICES = tuple([(date, date) for date in reversed(
    range(1930, datetime.date.today().year + 5))])

GENDER = (
    ('F', 'F'),
    ('M', 'M')
)
