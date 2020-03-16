from rest_framework import serializers

from buyers.models import Offer, BuyerContract
from contracts.models import ContractRelation
from forms.api.serializers import FieldRelatedField, FormSerializer
from partners.models import PartnerContract


class OfferSerializer(serializers.ModelSerializer):
    form = FieldRelatedField(many=True, read_only=True)

    class Meta:
        model = Offer
        fields = ['name', 'pk', 'contract', 'product', 'form']


class BuyerContractSerializer(serializers.ModelSerializer):
    form = FormSerializer(many=False, read_only=True)

    class Meta:
        model = BuyerContract
        fields = ['name', 'client', 'form', 'parent']


class PartnerSuppressionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractRelation
        fields = '__all__'
