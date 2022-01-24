from rest_framework import serializers

from django.db import models

from buyers.models import BuyerContract, BuyerGroup, OfferContract, \
    Offer, Portal
from caps.api.serializers import CapsSerializer
from contracts.api.serializers import TagSerializer
from deliveries.api.serializers import BuyerDeliverySerializer
from forms.api.serializers import FormSerializer


class BuyerIdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class BuyerIdNameSlugSerializer(BuyerIdNameSerializer):
    slug = serializers.CharField(max_length=255)


class OfferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Offer
        fields = ['name', 'pk', 'contract', 'product', 'id']


class OfferContractBaseSerializer(serializers.ModelSerializer):
    offer = serializers.SerializerMethodField(required=False)
    caps = CapsSerializer(read_only=True)
    client_data = serializers.SerializerMethodField(read_only=True)
    offer_urls = serializers.SerializerMethodField()
    inherited_minimum_score = serializers.ReadOnlyField()

    class Meta:
        model = OfferContract
        exclude = ['lft', 'rght', 'tree_id', 'level']

    def get_offer(self, offercontract):
        if hasattr(offercontract, 'offer'):
            return offercontract.offer.id

    def get_client_data(self, offercontract):
        return BuyerIdNameSlugSerializer(offercontract.parent.client).data

    def get_offer_urls(self, offercontract):
        portals = Portal.objects.all().annotate(offer_id=models.Value(
            offercontract.id, output_field=models.IntegerField()))
        return PortalSerializer(portals, many=True).data


class OfferContractSerializer(OfferContractBaseSerializer):
    form = FormSerializer(read_only=True)
    buyer_ancestors = serializers.SerializerMethodField()
    parent_data = serializers.SerializerMethodField()
    inherited_tags = TagSerializer(many=True, read_only=True)
    inherited_notes = serializers.SerializerMethodField()

    def get_parent_data(self, offercontract):
        return BuyerIdNameSerializer(offercontract.parent).data

    def get_buyer_ancestors(self, offercontract):
        return BuyerIdNameSerializer(offercontract.parent.get_ancestors(
            include_self=True), many=True).data

    def get_inherited_notes(self, offercontract):
        return offercontract.inherited_notes.values('pk', 'notes')


class BuyerContractGroupSerializer(serializers.ModelSerializer):
    contract = serializers.SerializerMethodField('contract_id')
    buyer_group_name = serializers.SerializerMethodField('group_name')

    class Meta:
        model = BuyerContract
        fields = ['contract', 'buyer_group', 'buyer_group_name']

    def contract_id(self, contract):
        return contract.id

    def group_name(self, contract):
        return contract.buyer_group.name


class BuyerContractBaseSerializer(serializers.ModelSerializer):
    caps = CapsSerializer(read_only=True)
    children = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    offer_contracts = serializers.SerializerMethodField()
    inherited_minimum_score = serializers.ReadOnlyField()

    class Meta:
        model = BuyerContract
        exclude = ['lft', 'rght', 'tree_id', 'level']

    def get_offer_contracts(self, buyer_contract):
        return buyer_contract.offer_contracts.values_list('pk', flat=True)


class BuyerContractSerializer(BuyerContractBaseSerializer):
    form = FormSerializer(read_only=True)
    client_data = serializers.SerializerMethodField()
    deliveries = BuyerDeliverySerializer(many=True, read_only=True)
    ancestor_buyer_group = BuyerContractGroupSerializer(read_only=True)
    descendant_buyer_groups = BuyerContractGroupSerializer(many=True,
                                                           read_only=True)
    inherited_tags = TagSerializer(read_only=True, many=True)
    inherited_channels = serializers.SerializerMethodField()
    ancestors = serializers.SerializerMethodField()
    inherited_notes = serializers.SerializerMethodField()

    def get_inherited_channels(self, buyer_contract):
        return buyer_contract.inherited_channels.values_list('pk', flat=True)

    def get_client_data(self, contract):
        return BuyerIdNameSlugSerializer(contract.client).data

    def get_ancestors(self, contract):
        # Returns a DESCENDING list of contract ancestors
        return BuyerIdNameSerializer(contract.get_ancestors(), many=True).data

    def get_inherited_notes(self, offercontract):
        return offercontract.inherited_notes.values('pk', 'notes')


class BuyerGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerGroup
        fields = ['id', 'name']


class BuyerContractStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerContract
        fields = ['id', 'name', 'status', 'activate_at']


class OfferContractStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfferContract
        fields = ['id', 'name', 'status', 'activate_at']


class FpiFieldSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    label = serializers.CharField()
    mapping = serializers.CharField()
    type = serializers.CharField()
    offer_contract_ids = serializers.ListField()
    multi_select = serializers.BooleanField(required=False)
    options = serializers.ListField(required=False)


class FpiOfferContractSerializer(serializers.Serializer):
    offer_contract_id = serializers.IntegerField()
    product = serializers.CharField()
    brand = serializers.CharField()
    vertical = serializers.CharField()
    status = serializers.CharField()
    locations = serializers.ListField(required=False)


class FpiBuyerSerializer(serializers.Serializer):
    contract_name = serializers.CharField()
    buyer_contract_fields = FpiFieldSerializer(many=True)
    buyer_contract_locations = serializers.ListField(required=False)
    offer_contract_fields = FpiFieldSerializer(many=True)
    offer_contracts = FpiOfferContractSerializer(many=True)


class PortalSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = Portal
        fields = ['name', 'base_url', 'url']

    def get_url(self, portal):
        if hasattr(portal, 'offer_id'):
            return portal.url(portal.offer_id)
        else:
            return portal.base_url
