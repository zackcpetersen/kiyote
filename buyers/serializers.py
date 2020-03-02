from rest_framework import serializers

from buyers.models import Offer
from forms.serializers import FieldRelatedField


class OfferSerializer(serializers.ModelSerializer):
    form = FieldRelatedField(many=True, read_only=True)

    class Meta:
        model = Offer
        fields = ['name', 'pk', 'contract', 'product', 'form']
