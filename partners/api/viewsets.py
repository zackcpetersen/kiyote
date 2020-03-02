from rest_framework import viewsets

from partners.api.serializers import PartnerContractSerializer, CampaignSerializer

from partners.models import PartnerContract, Campaign


class CampaignViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    queryset = Campaign.objects.all().order_by('-created_at')
    serializer_class = CampaignSerializer


class PartnerContractViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    queryset = PartnerContract.objects.all().order_by('-created_at')
    serializer_class = PartnerContractSerializer


