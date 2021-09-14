from rest_framework import serializers

from buyers.models import BuyerContract, BuyerGroup, OfferContract, \
    Offer, OfferUrl, Portal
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


class OfferUrlSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfferUrl
        fields = ['id', 'buyer_contract', 'website_url', 'offer_uri']


class OfferContractSerializer(serializers.ModelSerializer):
    client_data = serializers.SerializerMethodField(read_only=True)
    form = FormSerializer(read_only=True)
    caps = CapsSerializer(read_only=True)
    offer = serializers.SerializerMethodField(required=False)
    buyer_ancestors = serializers.SerializerMethodField()
    parent_data = serializers.SerializerMethodField()
    inherited_tags = TagSerializer(many=True, read_only=True)
    offer_urls = serializers.SerializerMethodField()

    class Meta:
        model = OfferContract
        fields = ['id', 'name', 'client', 'client_data', 'offer', 'form',
                  'parent_data', 'parent', 'buyer_ancestors', 'caps', 'geo',
                  'status', 'activate_at', 'offer_data', 'tags',
                  'inherited_tags', 'toggle_geo_inheritance', 'offer_urls']

    def get_offer(self, offercontract):
        if hasattr(offercontract, 'offer'):
            return offercontract.offer.id

    def get_parent_data(self, offercontract):
        return BuyerIdNameSerializer(offercontract.parent).data

    def get_client_data(self, offercontract):
        return BuyerIdNameSlugSerializer(offercontract.parent.client).data

    def get_buyer_ancestors(self, offercontract):
        return BuyerIdNameSerializer(offercontract.parent.get_ancestors(
            include_self=True), many=True).data

    def get_offer_urls(self, offercontract):
        portals = Portal.objects.all()
        offer_urls = []
        for portal in portals:
            offer_urls.append(portal.url(offercontract.id))
        return offer_urls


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


class BuyerContractSerializer(serializers.ModelSerializer):
    form = FormSerializer(read_only=True)
    caps = CapsSerializer(read_only=True)
    client_data = serializers.SerializerMethodField()
    deliveries = BuyerDeliverySerializer(many=True, read_only=True)
    children = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    offer_contracts = serializers.SerializerMethodField()
    ancestor_buyer_group = BuyerContractGroupSerializer(read_only=True)
    descendant_buyer_groups = BuyerContractGroupSerializer(many=True,
                                                           read_only=True)
    ancestors = serializers.SerializerMethodField()
    inherited_tags = TagSerializer(read_only=True, many=True)

    class Meta:
        model = BuyerContract
        fields = ['name', 'rpl', 'client', 'client_data', 'form', 'parent',
                  'caps', 'geo', 'deliveries', 'channels', 'vertical',
                  'buyer_group', 'ancestor_buyer_group',
                  'descendant_buyer_groups', 'revenue_method', 'status',
                  'activate_at', 'id', 'children', 'descendants',
                  'offer_contracts', 'ancestors', 'offer_url_template',
                  'toggle_geo_inheritance', 'warm_call_transfer', 'tags',
                  'inherited_tags']

    def get_offer_contracts(self, buyer_contract):
        return OfferContract.objects.filter(
            parent=buyer_contract
        ).values_list('pk', flat=True)

    def get_ancestors(self, contract):
        # Returns a DESCENDING list of contract ancestors
        return BuyerIdNameSerializer(contract.get_ancestors(), many=True).data

    def get_client_data(self, contract):
        return BuyerIdNameSlugSerializer(contract.client).data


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
    class Meta:
        model = Portal
        fields = '__all__'
