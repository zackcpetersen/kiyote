TRANSACTION_STATUS_INITIALIZED = 'initialized'
TRANSACTION_STATUS_SUCCESS = 'success'
TRANSACTION_STATUS_FAILED = 'failed'
TRANSACTION_STATUS_SKIPPED = 'skipped'
TRANSACTION_STATUS_PENDING = 'pending'
TRANSACTION_STATUS_PROCESSING = 'processing'

TRANSACTION_STATUS_CHOICES = (
    (TRANSACTION_STATUS_INITIALIZED, 'Initialized'),
    (TRANSACTION_STATUS_SUCCESS, 'Success'),
    (TRANSACTION_STATUS_FAILED, 'Failed'),
    (TRANSACTION_STATUS_SKIPPED, 'Skipped'),
    (TRANSACTION_STATUS_PENDING, 'Pending'),
    (TRANSACTION_STATUS_PROCESSING, 'Processing'),
)

TRANSACTION_TEST_EMAIL = 'test_email'
TRANSACTION_CHANNELS = 'channels'
TRANSACTION_DUPES = 'dupes'
TRANSACTION_BUYER_GROUP = 'buyer_groups'
TRANSACTION_FORMS = 'forms'
TRANSACTION_SCORING = 'scoring'
TRANSACTION_CAPS = 'caps'
TRANSACTION_SUPPRESSIONS = 'suppressions'
TRANSACTION_GEOS = 'geos'
TRANSACTION_PING_BACK = 'ping_back'
TRANSACTION_DELIVERIES = 'deliveries'
TRANSACTION_REVENUE = 'revenue'

TRANSACTION_TYPE_CHOICES = [
    (TRANSACTION_CHANNELS, 'ChannelTransaction'),
    (TRANSACTION_DUPES, 'DuplicateTransaction'),
    (TRANSACTION_BUYER_GROUP, 'BuyerGroupTransaction'),
    (TRANSACTION_FORMS, 'FormTransaction'),
    (TRANSACTION_SCORING, 'ScoringTransaction'),
    (TRANSACTION_CAPS, 'CapTransaction'),
    (TRANSACTION_SUPPRESSIONS, 'SuppressionTransaction'),
    (TRANSACTION_GEOS, 'GeoTransaction'),
    (TRANSACTION_PING_BACK, 'PingBackTransaction'),
    (TRANSACTION_DELIVERIES, 'DeliveryTransaction'),
    (TRANSACTION_REVENUE, 'RevenueTransaction'),
]

# all stages
GEOS = (0, TRANSACTION_GEOS, 'Geos Check', 'GeoStage')
FORMS = (1, TRANSACTION_FORMS, 'Forms Check', 'FormStage')
SCORING = (2, TRANSACTION_SCORING, 'Scoring Check', 'ScoringStage')
CHANNELS = (3, TRANSACTION_CHANNELS, 'Channels Check', 'ChannelStage')
DUPES = (4, TRANSACTION_DUPES, 'Duplicates Check', 'DuplicateStage')
CAPS = (5, TRANSACTION_CAPS, 'Caps Check', 'CapStage')
BUYER_GROUP = (6, TRANSACTION_BUYER_GROUP, 'Buyer Group Duplicate Check', 'BuyerGroupStage')
SUPPRESSIONS = (7, TRANSACTION_SUPPRESSIONS, 'Suppressions Check', 'SuppressionStage')
TEST_EMAIL = (8, TRANSACTION_TEST_EMAIL, 'Test Email Check', 'TestEmailStage')
DELIVERIES = (9, TRANSACTION_DELIVERIES, 'Lead Delivery', 'DeliveryStage')
REVENUE = (10, TRANSACTION_REVENUE, 'Revenue', 'RevenueStage')
PING_BACK = (11, TRANSACTION_PING_BACK, 'Ping Back', 'PingBackStage')

INTEGRATION_STAGE_ORDER = (
    CHANNELS,
    SUPPRESSIONS,
    DELIVERIES,
    PING_BACK,
    REVENUE
)

INTEGRATION_SYNCHRONOUS_ORDER = (
    CHANNELS,
    SUPPRESSIONS
)

# Sorting by order (first arg in tuple)
INTEGRATION_ASYNCHRONOUS_ORDER = sorted(set(INTEGRATION_STAGE_ORDER) - set(INTEGRATION_SYNCHRONOUS_ORDER),
                                        key=lambda x: x[0])

INTERNAL_STAGE_ORDER = (
    GEOS,
    FORMS,
    SCORING,
    CHANNELS,
    DUPES,
    CAPS,
    BUYER_GROUP,
    SUPPRESSIONS,
    TEST_EMAIL,
    DELIVERIES,
    REVENUE,
    PING_BACK
)

INTERNAL_SYNCHRONOUS_ORDER = (
    GEOS,
    FORMS,
    SCORING,
    CHANNELS,
    DUPES,
    CAPS,
    BUYER_GROUP,
    SUPPRESSIONS,
    TEST_EMAIL
)

# Sorting by first arg in tuple, order
INTERNAL_ASYNCHRONOUS_ORDER = sorted(set(INTERNAL_STAGE_ORDER) - set(INTERNAL_SYNCHRONOUS_ORDER),
                                     key=lambda x: x[0])

REGEX_TYPE_INVARIANT = 'Invariant - {}'
REGEX_TYPE_NUMBER = 'Number - (\d+)'
REGEX_TYPE_NUMBER_FIXED = 'Number_fixed - (\d{{{}}})'
REGEX_TYPE_VARIABLE = 'Variable - (.+)'

REGEX_VALUE_INVARIANT = '{}'
REGEX_VALUE_NUMBER = '(\d+)'
REGEX_VALUE_NUMBER_FIXED = '(\d{{{}}})'
REGEX_VALUE_VARIABLE = '(.+)'

REGEX_GENERATOR_VALUES = (
    (REGEX_VALUE_INVARIANT, REGEX_TYPE_INVARIANT),
    (REGEX_VALUE_NUMBER, REGEX_TYPE_NUMBER),
    (REGEX_VALUE_NUMBER_FIXED, REGEX_TYPE_NUMBER_FIXED),
    (REGEX_VALUE_VARIABLE, REGEX_TYPE_VARIABLE)
)

TEST_EMAIL_STRINGS = [
    'test@',
    '@test'
]

FUSION_URL = 'https://fusion.neutroninteractive.com'

ALLOWED_BULK_UPDATE_LEAD_FIELDS = [
    ('sold_at', 'sold_at'),
    ('returned_at', 'returned_at'),
    ('revenue', 'revenue'),
    ('campaign', 'campaign'),
    ('offer', 'offer'),
    ('api_contract', 'api_contract')
]
