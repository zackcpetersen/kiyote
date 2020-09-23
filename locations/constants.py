PLANET_EARTH = 'Earth'
SCOPE_PLANET = 'planet'
SCOPE_COUNTRY = 'country'
SCOPE_REGION = 'region'
SCOPE_CITY = 'city'
SCOPE_POSTAL_CODE = 'postal_code'
SCOPE_CHOICES = (
    (SCOPE_PLANET, 'Planet'),
    (SCOPE_COUNTRY, 'Country'),
    (SCOPE_REGION, 'Region'),
    (SCOPE_CITY, 'City'),
    (SCOPE_POSTAL_CODE, 'Postal Code'),
)

DOWNLOAD_CSV_HEADERS = ['iso', 'country', 'region1', 'locality',
                        'postcode', 'iso2']
