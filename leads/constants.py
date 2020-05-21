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

INTERNAL_SCRUB_ORDER = (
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
