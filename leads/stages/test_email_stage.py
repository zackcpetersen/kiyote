import datetime
import pytz

from leads.api.serializers import TestEmailTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, TRANSACTION_TEST_EMAIL
from leads.stages.base_stage import StageInterface
from leads.models import *
from neutron.celery import app


class TestEmailStage(StageInterface):
    @staticmethod
    @app.task(name="leads.stages.TestEmailStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        transaction = TestEmailTransaction(
            type=TRANSACTION_TEST_EMAIL,
            lead=lead, status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)
        is_test, exceptions = lead.check_test_email()

        if is_test:
            transaction.response = str(exceptions)
            transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
            transaction.status = TRANSACTION_STATUS_FAILED
            transaction.save()
            return False, TestEmailTransactionSerializer(transaction).data

        email = lead.lead_data.get('email')
        transaction.response = "Lead with email: {} is not test".format(email)
        transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
        transaction.status = TRANSACTION_STATUS_SUCCESS
        transaction.save()
        return True, TestEmailTransactionSerializer(transaction).data
