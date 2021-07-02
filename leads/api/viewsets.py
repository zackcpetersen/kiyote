import copy

from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework import mixins
from rest_framework.permissions import IsAuthenticated
from rest_framework import views, viewsets
from rest_framework.response import Response

from leads.constants import INTERNAL_SCRUB_ORDER
from leads.controllers import LeadStageController
from leads.forms import LeadSubmitForm
from leads.models import Lead, Reason, RegexPiece, ReasonMapping, Transaction
from leads.api.serializers import LeadPageSerializer, ReasonSerializer, RegexPieceSerializer, ReasonMappingSerializer, \
    TransactionSerializer, LeadSerializer

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadhoop.controller import LeadHoopController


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
            lead_controller = LeadCreationController(parent_search, form, request)
            stages_controller = LeadStageController(lead=lead_controller.lead, stages=lead_controller.stage_order)
            successful = stages_controller.execute_stages(False)
            lead_controller.stage_status['successful'] = successful
            return Response(status=200, data=lead_controller.stage_status)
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


class TransactionViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer

    def list(self, request, *args, **kwargs):
        queryset = Transaction.objects.filter(group_uuid=request.GET.get('group_uuid'))
        serializer = TransactionSerializer(queryset, many=True)
        return Response(serializer.data)

class LeadViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
