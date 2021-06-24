from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework import mixins
from rest_framework.permissions import IsAuthenticated
from rest_framework import views, viewsets
from rest_framework.response import Response

from leads.constants import INTERNAL_SCRUB_ORDER
from leads.controllers import LeadStageController
from leads.forms import LeadSubmitForm
from leads.models import Lead, Reason, RegexPiece, ReasonMapping
from leads.api.serializers import LeadPageSerializer, ReasonSerializer, RegexPieceSerializer, ReasonMappingSerializer


class LeadRetrieveUpdateViewSet(viewsets.GenericViewSet,
                                mixins.RetrieveModelMixin,
                                mixins.UpdateModelMixin):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Lead.objects.all().select_related(
        'campaign__contract__client',
        'campaign__contract__pricing_tier_group',
        'campaign__contract__channel',
        'offer__product__product_group__brand',
        'offer__product__product_group__campus',
        'offer__contract__parent__client')
    serializer_class = LeadPageSerializer


class SubmissionView(views.APIView):
    # authentication_classes = [SessionAuthentication, TokenAuthentication]
    # permission_classes = [IsAuthenticated]

    def post(self, request):
        form = LeadSubmitForm(request.data)
        if form.is_valid():
            parent_search = form.cleaned_data['search_id']
            if form.cleaned_data.get('external_search'):
                # TODO submit to external offer - create lead
                return Response(status=200, data=None)
            offer_form = form.cleaned_data['offer'].contract.form.generate(request.data)
            if offer_form.is_valid():
                campaign = parent_search.campaign
                lead_data = {**parent_search.search_params,
                             **offer_form.cleaned_data}
                lead = Lead.objects.create(
                    offer=form.cleaned_data.get('offer'),
                    campaign=campaign,
                    data=lead_data)

                #change to syncrenous stages only
                stages = INTERNAL_SCRUB_ORDER
                controller = LeadStageController(lead=lead, stages=stages)
                successful = controller.execute_stages(False)
                if successful:
                    data = {'lead_id': lead.pk,
                            'campaign': campaign.code}
                    return Response(status=200, data=data)
                else:
                    return Response(status=400)
            return Response(status=400, data=offer_form.errors)
        return Response(status=400, data=form.errors)


class ReasonViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Reason.objects.all()
    serializer_class = ReasonSerializer


class RegexPieceViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = RegexPiece.objects.all()
    serializer_class = RegexPieceSerializer


class ReasonMappingViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = ReasonMapping.objects.all()
    serializer_class = ReasonMappingSerializer
