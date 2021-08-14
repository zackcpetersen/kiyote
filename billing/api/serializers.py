from rest_framework import serializers

from analytics.api.serializers import ContractSerializer
from billing.models import Payable, Receivable


class PayableModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payable
        fields = '__all__'


class ReceivableModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Receivable
        fields = '__all__'


class BillingConractSerializer(ContractSerializer):
    existing_invoices = serializers.SerializerMethodField()

    def get_existing_invoices(self, controller):
        invoice_data = []
        for invoice in controller.existing_invoices:
            if isinstance(invoice, Payable):
                invoice_data.append(PayableModelSerializer(invoice).data)
            elif isinstance(invoice, Receivable):
                invoice_data.append(ReceivableModelSerializer(invoice).data)

        return invoice_data
