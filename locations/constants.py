PLANET_EARTH = 'Earth'
SCOPE_PLANET = 'planet'
SCOPE_COUNTRY = 'country'
SCOPE_REGION = 'region'
SCOPE_POSTAL_REGION = 'postal_region'
SCOPE_CITY = 'city'
SCOPE_POSTAL_CODE = 'postal_code'
SCOPE_CHOICES = (
    (SCOPE_PLANET, 'Planet'),
    (SCOPE_COUNTRY, 'Country'),
    (SCOPE_REGION, 'Region'),
    (SCOPE_POSTAL_REGION, 'Postal Region'),
    (SCOPE_CITY, 'City'),
    (SCOPE_POSTAL_CODE, 'Postal Code'),
)

SCOPE_HIERARCHY_CITIES = (
    SCOPE_PLANET,
    SCOPE_COUNTRY,
    SCOPE_REGION,
    SCOPE_CITY,
    SCOPE_POSTAL_CODE,
)

CSV_FILE_PATH = '/home/mickey/Downloads/GeoPC_US_Places/GeoPC_US_Places.csv'
CREATE_LOCATION_MESSAGE = 'Creating {} under {}'
