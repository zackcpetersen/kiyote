from rest_framework import serializers

from analytics.api.serializers import AnalyticsIdNameSlugSerializer, ContractSerializer
from billing.models import Payable, Receivable


class PayableModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payable
        fields = '__all__'


class ReceivableModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Receivable
        fields = '__all__'


class BillingContractSerializer(ContractSerializer):
    client = AnalyticsIdNameSlugSerializer(required=False)
    invoices = serializers.SerializerMethodField()

    def get_invoices(self, controller):
        invoice_data = []
        for invoice in controller.invoices:
            if isinstance(invoice, Payable):
                invoice_data.append(PayableModelSerializer(invoice).data)
            elif isinstance(invoice, Receivable):
                invoice_data.append(ReceivableModelSerializer(invoice).data)

        return invoice_data
