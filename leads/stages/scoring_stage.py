import datetime
import pytz

from leads.api.serializers import ScoringTransactionSerializer
from leads.constants import TRANSACTION_STATUS_SUCCESS, \
    TRANSACTION_STATUS_FAILED, TRANSACTION_STATUS_INITIALIZED, \
    TRANSACTION_STATUS_SKIPPED, TRANSACTION_SCORING
from leads.models import Lead, ScoringTransaction
from leads.stages.base_stage import StageInterface
from neutron.celery import app


class ScoringStage(StageInterface):
    @staticmethod
    @app.task(name="leads.stages.ScoringStage.process")
    def process(lead_pk, transaction_group_uuid):
        lead = Lead.objects.get(pk=lead_pk)
        transaction = ScoringTransaction(
            type=TRANSACTION_SCORING, lead=lead,
            status=TRANSACTION_STATUS_INITIALIZED,
            group_uuid=transaction_group_uuid)

        lead_data = lead.data.get('submit_data') or lead.lead_data
        offer_contract = lead.offer.contract
        score_passing, exceptions = offer_contract.passing_form_score(lead_data)

        if score_passing:
            transaction.response = 'Passing Score for OfferContract: {} - {}'.format(
                offer_contract.pk, offer_contract.name)
            transaction.status = TRANSACTION_STATUS_SUCCESS
        else:
            transaction.response = str(exceptions)
            transaction.status = TRANSACTION_STATUS_FAILED

        transaction.completed_at = datetime.datetime.now(tz=pytz.UTC)
        transaction.save()
        return score_passing, ScoringTransactionSerializer(transaction).data
