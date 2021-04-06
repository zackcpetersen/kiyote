from rest_framework import serializers

from buyers.models import BuyerContract, BuyerGroup, OfferContract,  Offer
from caps.api.serializers import CapsSerializer
from deliveries.api.serializers import BuyerDeliverySerializer
from forms.api.serializers import FormSerializer


class IdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class IdNameSlugSerializer(IdNameSerializer):
    slug = serializers.CharField(max_length=255)


class OfferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Offer
        fields = ['name', 'pk', 'contract', 'product', 'id']


class OfferContractSerializer(serializers.ModelSerializer):
    client_data = serializers.SerializerMethodField(read_only=True)
    form = FormSerializer(read_only=True)
    caps = CapsSerializer(read_only=True)
    offer = serializers.SerializerMethodField(required=False)
    buyer_ancestors = serializers.SerializerMethodField()
    parent_data = serializers.SerializerMethodField()

    class Meta:
        model = OfferContract
        fields = ['id', 'name', 'client', 'client_data', 'offer', 'form', 'parent_data', 'parent', 'buyer_ancestors',
                  'caps', 'geo', 'status', 'scheduled_start', 'offer_data']

    def get_offer(self, offercontract):
        if hasattr(offercontract, 'offer'):
            return offercontract.offer.id

    def get_parent_data(self, offercontract):
        return IdNameSerializer(offercontract.parent).data

    def get_client_data(self, offercontract):
        return IdNameSlugSerializer(offercontract.parent.client).data

    def get_buyer_ancestors(self, offercontract):
        return IdNameSerializer(offercontract.parent.get_ancestors(include_self=True), many=True).data


class BuyerGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerGroup
        fields = ['id', 'name']


class BuyerContractSerializer(serializers.ModelSerializer):
    form = FormSerializer(many=False, read_only=True)
    caps = CapsSerializer(many=False, read_only=True)
    client_data = serializers.SerializerMethodField()
    deliveries = BuyerDeliverySerializer(many=True, read_only=True)
    children = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    offer_contracts = serializers.SerializerMethodField()
    buyer_group = BuyerGroupSerializer(many=False, read_only=True)
    ancestors = serializers.SerializerMethodField()

    class Meta:
        model = BuyerContract
        fields = ['name', 'rpl', 'client', 'client_data', 'form', 'parent',
                  'caps', 'geo', 'deliveries', 'channels', 'buyer_group',
                  'revenue_method', 'status', 'scheduled_start', 'id',
                  'children', 'descendants', 'offer_contracts', 'ancestors']

    @staticmethod
    def get_offer_contracts(self, buyer_contract):
        return OfferContract.objects.filter(
            parent=buyer_contract
        ).values_list('pk', flat=True)

    @staticmethod
    def get_ancestors(self, contract):
        # Returns a DESCENDING list of contract ancestors
        return [IdNameSerializer(contr).data for contr in contract.get_ancestors()]

    @staticmethod
    def get_client_data(self, contract):
        return IdNameSlugSerializer(contract.client).data


class BuyerContractStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerContract
        fields = ['id', 'name', 'status', 'scheduled_start']


class OfferContractStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfferContract
        fields = ['id', 'name', 'status', 'scheduled_start']
