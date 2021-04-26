from rest_framework.authentication import SessionAuthentication, BasicAuthentication, TokenAuthentication
from rest_framework import mixins
from rest_framework.permissions import IsAuthenticated
from rest_framework import views, viewsets
from rest_framework.response import Response

from leads.constants import INTERNAL_SCRUB_ORDER
from leads.controllers import LeadStageController
from leads.forms import LeadSubmitForm
from leads.models import Lead, Reason, RegexPiece, ReasonMapping, Transaction
from leads.api.serializers import LeadPageSerializer, ReasonSerializer, RegexPieceSerializer, ReasonMappingSerializer, \
    TransactionSerializer, LeadModelSerializer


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
    authentication_classes = [SessionAuthentication, BasicAuthentication]

    def post(self, request):
        form = LeadSubmitForm(request.data)
        if form.is_valid():
            # CREATE LEAD
            lead = Lead.objects.create(
                offer=form.cleaned_data.get('offer'),
                campaign=form.cleaned_data.get('campaign'),
                data=request.data)

            #change to syncrenous stages only
            stages = INTERNAL_SCRUB_ORDER
            controller = LeadStageController(lead=lead, stages=stages)
            successful = controller.execute_stages(False)
            if successful:
                return Response(status=200)
            else:
                return Response(status=400)

        else:
            print("INVALID")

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
    serializer_class = LeadModelSerializer
