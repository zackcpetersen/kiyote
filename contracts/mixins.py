import threading

from django.db import models
from django.db.models.signals import pre_save
from django.dispatch import receiver
from rest_framework.response import Response

import buyers
from buyers.exceptions import ContractIsBelowMinimumRpl
from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from deliveries.models import BuyerDelivery, IntegrationDelivery
from forms.models import Field, Form, InjectedField
import integrations
import partners

# LEAVE IMPORTED TYPES EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from buyers.preprocessors import *
from deliveries.types import *


def check_contract_vertical(instance):
    if (parent := instance.parent) or instance.vertical:
        if parent and parent.vertical != instance.vertical:
            raise contract_exceptions.InheritedVerticalException()
        elif parent and parent.vertical and not instance.vertical:
            instance.vertical = parent.vertical
    else:
        raise contract_exceptions.VerticalRequiredException(instance)


@receiver(pre_save, sender='buyers.BuyerContract')
def check_buyer_contract_vertical(sender, instance, **kwargs):
    check_contract_vertical(instance)


@receiver(pre_save, sender='integrations.ApiIntegrationContract')
def check_integration_contract_vertical(sender, instance, **kwargs):
    check_contract_vertical(instance)


@receiver(pre_save, sender='contracts.Vertical')
def add_vertical_form(sender, instance, **kwargs):
    if not instance.form:
        instance.form = Form.objects.create()


@receiver(pre_save, sender='contracts.ContractRelation')
def check_contract_relations(sender, instance, **kwargs):
    """
    Check that either buyer_contract or integration_contract exists and NOT both
    """
    both_contracts = instance.buyer_contract and instance.integration_contract
    neither_contracts = not instance.buyer_contract and not instance.integration_contract
    if both_contracts or neither_contracts:
        raise contract_exceptions.ContractRelationException()


pre_save.connect(check_buyer_contract_vertical, sender='buyers.BuyerContract')
pre_save.connect(check_integration_contract_vertical, sender='integrations.ApiIntegrationContract')
pre_save.connect(add_vertical_form, sender='contracts.Vertical')
pre_save.connect(check_contract_relations, sender='contracts.ContractRelation')


class ContractFormMixin(models.Model):
    form = models.OneToOneField(Form, null=True, blank=True,
                                on_delete=models.SET_NULL)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.form is None:
            self.form = Form.objects.create()
        super(ContractFormMixin, self).save(*args, **kwargs)


class StatusMixin(models.Model):
    status = models.CharField(max_length=40,
                              choices=contract_constants.CONTRACT_STATUS_CHOICES,
                              default=contract_constants.STATUS_PAUSED)

    class Meta:
        abstract = True

    @property
    def inherited_status(self):
        """
        Returns highest level inherited status if not active and if it differs from self.status
        """
        contract, class_name = self.get_contract_type()
        inherited = contract.get_ancestors(include_self=True).exclude(
            status=self.status).exclude(status=contract_constants.STATUS_ACTIVE)
        if inherited.exists():
            return inherited.first().status
        return self.status


class ScheduledStartMixin(models.Model):
    activate_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        abstract = True


class ContractDeliveriesMixin:
    """
    Only to be used with Buyer and Api Integration Contracts
    """
    def __init__(self, *args, **kwargs):
        super(ContractDeliveriesMixin, self).__init__(*args, **kwargs)
        self.threads = []
        self.output_deliveries = []

    def make_deliveries(self, delivery, lead_data, testing, type):
        delivery_instance = eval(type)(lead_data, delivery, testing=testing)
        self.output_deliveries.append(delivery_instance.deliver())

    def attempt_deliveries(self, lead_data):
        class_name = self.__class__.__name__

        ancestor_deliveries = self.get_ancestors(ascending=True, include_self=True).filter(
            deliveries__isnull=False).values_list('deliveries__pk', flat=True)
        if class_name == 'BuyerContract':
            deliveries = BuyerDelivery.objects.filter(pk__in=ancestor_deliveries)
        else:
            deliveries = IntegrationDelivery.objects.filter(pk__in=ancestor_deliveries)

        for delivery in deliveries:
            if class_name == 'BuyerContract':
                testing = delivery.buyer_contract.inherited_status == contract_constants.STATUS_TESTING
            else:
                testing = delivery.integration_contract.inherited_status == contract_constants.STATUS_TESTING
            delivery_thread = threading.Thread(target=self.make_deliveries,
                                               args=(delivery, lead_data, testing,
                                                     delivery.base_delivery.type))
            delivery_thread.start()
            self.threads.append(delivery_thread)

        for thread in self.threads:
            thread.join()

        return self.output_deliveries


class ContractVerticalMixin(models.Model):
    vertical = models.ForeignKey('contracts.Vertical',
                                 on_delete=models.PROTECT,
                                 default=1)

    class Meta:
        abstract = True


class ContractBillingIdMixin(models.Model):
    billing_id = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        abstract = True


class RevenueMethodMixin(models.Model):
    revenue_method = models.ForeignKey('deliveries.BuyerDelivery', null=True,
                                       blank=True, on_delete=models.SET_NULL)

    class Meta:
        abstract = True

    @property
    def inherited_revenue_method(self):
        contract, class_name = self.get_contract_type()
        if class_name in ['BuyerContract', 'ApiIntegrationContract']:
            revenue_method_contract = contract.get_ancestors(include_self=True, ascending=True).filter(
                revenue_method__isnull=False).first()
            return revenue_method_contract.revenue_method if revenue_method_contract else None
        msg = 'Only Buyer and Integration Contracts can have a revenue method'
        raise contract_exceptions.InvalidContractTypeException(msg)


class InheritedFieldsMixin:
    @property
    def inherited_fields(self):
        """
        Returns all inherited fields (including fields on self.form) - if contract is an OfferContract,
        this automatically grabs its parent and ancestor fields
        """
        contract, class_name = self.get_contract_type()
        form_field_pks = contract.get_ancestors(include_self=True).values_list('form__fields__pk', flat=True)
        inherited_fields = Field.objects.filter(pk__in=form_field_pks)
        if 'Buyer' in class_name:
            inherited_fields = inherited_fields.order_by('form__buyercontract__level', 'order')
        elif 'Partner' in class_name:
            inherited_fields = inherited_fields.order_by('form__partnercontract__level', 'order')
        elif 'Offer' in class_name and self.form.fields.exists():
            inherited_fields |= self.form.fields.all().order_by('order')
        return inherited_fields.select_related(
            'textfield__base_field', 'optionfield__base_field', 'hiddenfield__base_field', 'booleanfield__base_field'
        ).prefetch_related('optionfield__options', 'optionfield__options__base_option')


class InheritedInjectedFieldsMixin:
    @property
    def inherited_injected_fields(self):
        """
        Returns all inherited injected fields including self
        """
        contract, class_name = self.get_contract_type()
        injected_field_pks = []
        manager = self.assign_manager_for_contract_type(contract)
        injected_field_pks.extend(manager.get_queryset_ancestors(manager.filter(pk=contract.pk), include_self=True).filter(
            form__injected_fields__isnull=False).values_list('form__injected_fields__pk', flat=True))
        if 'Offer' in class_name and self.form.injected_fields.exists():
            injected_field_pks.append(self.form.injected_fields.values_list('pk', flat=True))
        return InjectedField.objects.filter(pk__in=injected_field_pks)

    def assign_manager_for_contract_type(self, contract):
        if isinstance(contract, buyers.models.BuyerContract):
            manager = buyers.models.BuyerContract.objects
        elif isinstance(contract, buyers.models.offerContract):
            manager = buyers.models.OfferContract.objects
        elif isinstance(contract, partners.models.PartnerContract):
            manager = partners.models.PartnerContract.objects
        elif isinstance(contract, integrations.models.ApiIntegrationContract):
            manager = integrations.models.ApiIntegrationContract.objects
        else:
            return 'Not a valid contract type.'
        return manager

class RplMixin(models.Model):
    rpl = models.DecimalField(max_digits=20, decimal_places=2, default=0.00)

    class Meta:
        abstract = True

    @property
    def inherited_rpl(self):
        ancestors = self.get_ancestors(ascending=True, include_self=True).filter(rpl__gt=0)
        if ancestors.exists():
            return ancestors.first().rpl
        return self.rpl

    def is_below_minimum_rpl(self, partner_contract, contract_rpl):
        if partner_contract.minimum_rpl:
            if contract_rpl < partner_contract.minimum_rpl:
                return True, [ContractIsBelowMinimumRpl(self)]
        return False, []


class ContractWarmCallMixin(models.Model):
    warm_call_transfer = models.BooleanField(default=False)

    class Meta:
        abstract = True

    @property
    def inherited_warm_call_transfer(self):
        return self.get_ancestors(include_self=True).filter(warm_call_transfer=True).exists()


class ContractNotesMixin(models.Model):
    notes = models.CharField(max_length=4108, null=True, blank=True)

    class Meta:
        abstract = True

    def get_values(self, queryset, class_name):
        return queryset.values('pk', 'notes').annotate(type=models.Value(class_name))

    @property
    def inherited_notes(self):
        # returns contract id, contract type, and notes
        contract, class_name = self.get_contract_type()
        notes = self.get_values(contract.get_ancestors(include_self=True).filter(
            notes__isnull=False), contract.__class__.__name__)
        if class_name == 'OfferContract':
            # cannot import buyers.models because of circular import
            offer_contract_notes = self.get_values(buyers.models.OfferContract.objects.filter(
                pk=self.pk, notes__isnull=False), class_name)
            notes = notes.union(offer_contract_notes)
        return notes


class ListViewMixin:
    def list(self, request, override_serializer, *args, **kwargs):
        # this is copied from rest_framework.generic.mixins.ListModelMixin
        # overriding the serializer to pass our own
        queryset = self.filter_queryset(self.get_queryset())

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = override_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = override_serializer(queryset, many=True)
        return Response(serializer.data)
