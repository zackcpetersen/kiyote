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
    (TRANSACTION_CAPS, 'CapTransaction'),
    (TRANSACTION_SUPPRESSIONS, 'SuppressionTransaction'),
    (TRANSACTION_GEOS, 'GeoTransaction'),
    (TRANSACTION_PING_BACK, 'PingBackTransaction'),
    (TRANSACTION_DELIVERIES, 'DeliveryTransaction'),
    (TRANSACTION_REVENUE, 'RevenueTransaction'),
]

INTEGRATION_STAGE_ORDER = (
    (TRANSACTION_CHANNELS, 'Channels Check', 'ChannelStage'),
    (TRANSACTION_SUPPRESSIONS, 'Suppressions Check', 'SuppressionStage'),
    (TRANSACTION_DELIVERIES, 'Lead Delivery', 'DeliveryStage'),
    (TRANSACTION_PING_BACK, 'Ping Back', 'PingBackStage'),
    (TRANSACTION_REVENUE, 'Revenue', 'RevenueStage')
)

INTERNAL_STAGE_ORDER = (
    (TRANSACTION_TEST_EMAIL, 'Test Email Check', 'TestEmailStage'),
    (TRANSACTION_CHANNELS, 'Channels Check', 'ChannelStage'),
    (TRANSACTION_DUPES, 'Duplicates Check', 'DuplicateStage'),
    (TRANSACTION_BUYER_GROUP, 'Buyer Group Duplicate Check', 'BuyerGroupStage'),
    (TRANSACTION_GEOS, 'Geos Check', 'GeoStage'),
    (TRANSACTION_FORMS, 'Forms Check', 'FormStage'),
    (TRANSACTION_CAPS, 'Caps Check', 'CapStage'),
    (TRANSACTION_SUPPRESSIONS, 'Suppressions Check', 'SuppressionStage'),
    (TRANSACTION_DELIVERIES, 'Lead Delivery', 'DeliveryStage'),
    (TRANSACTION_PING_BACK, 'Ping Back', 'PingBackStage'),
    (TRANSACTION_REVENUE, 'Revenue', 'RevenueStage')
)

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
