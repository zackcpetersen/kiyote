from __future__ import absolute_import, unicode_literals

import datetime

from celery import shared_task
from django_tenants.utils import get_tenant_model, tenant_context

from buyers.models import BuyerContract
from contracts import constants as contract_constants
from partners.models import PartnerContract


@shared_task
def run_tasks_all_schemas():
    for tenant in get_tenant_model().objects.exclude(schema_name='public'):
        with tenant_context(tenant):
            schedule_start_contracts.delay()


@shared_task
def schedule_start_contracts():
    """Task that sets all contracts scheduled to start to active"""
    print('My name is Zack')
    for model in [BuyerContract, PartnerContract]:
        model.objects.filter(scheduled_start=datetime.date.today()).update(
            scheduled_start=None,
            status=contract_constants.STATUS_ACTIVE)
