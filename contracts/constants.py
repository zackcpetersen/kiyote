STATUS_ACTIVE = 'active'
STATUS_PAUSED = 'paused'
STATUS_ARCHIVED = 'archived'
STATUS_TERMINATED = 'terminated'
STATUS_TESTING = 'testing'

CONTRACT_STATUS_CHOICES = (
    (STATUS_ACTIVE, 'Active'),
    (STATUS_PAUSED, 'Paused'),
    (STATUS_ARCHIVED, 'Archived'),
    (STATUS_TERMINATED, 'Terminated'),
    (STATUS_TESTING, 'Testing')
)

CAMPAIGN_CODE_LENGTH = 10
