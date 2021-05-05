from rest_framework.authentication import SessionAuthentication, BasicAuthentication, TokenAuthentication
from rest_framework import mixins
from rest_framework.permissions import IsAuthenticated
from rest_framework import views, viewsets
from rest_framework.response import Response

from leads.constants import INTERNAL_SCRUB_ORDER
from leads.controllers import LeadStageController
from leads.forms import LeadSubmitForm
from leads.models import Lead, Reason, RegexPiece, ReasonMapping, Transaction, ChannelTransaction,\
    DuplicateTransaction, GeoTransaction, FormTransaction, CapTransaction, SuppressionTransaction,\
    BuyerGroupTransaction, PingBackTransaction, DeliveryTransaction, RevenueTransaction
from leads.api.serializers import LeadPageSerializer, ReasonSerializer, RegexPieceSerializer, ReasonMappingSerializer, \
    TransactionSerializer, LeadModelSerializer, ChannelTransactionSerializer, DuplicateTransactionSerializer, \
    GeoTransactionSerializer, FormTransactionSerializer, CapTransactionSerializer, SuppressTransactionSerializer, \
    BuyerGroupTransactionSerializer, PingBackTransactionSerializer, DeliveryTransactionSerializer, \
    RevenueTransactionSerializer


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


class ChannelTransactionViewset(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = ChannelTransaction.objects.all()
    serializer_class = ChannelTransactionSerializer


class DuplicateTransactionViewset(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = DuplicateTransaction.objects.all()
    serializer_class = DuplicateTransactionSerializer


class GeoTransactionViewset(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = GeoTransaction.objects.all()
    serializer_class = GeoTransactionSerializer


class FormTransactionViewset(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = FormTransaction.objects.all()
    serializer_class = FormTransactionSerializer


class CapTransactionViewset(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = CapTransaction.objects.all()
    serializer_class = CapTransactionSerializer


class SuppressionTransactionViewset(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = SuppressionTransaction.objects.all()
    serializer_class = SuppressTransactionSerializer


class BuyerGroupTransactionViewset(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = BuyerGroupTransaction.objects.all()
    serializer_class = BuyerGroupTransactionSerializer


class PingBackTransactionViewset(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = PingBackTransaction.objects.all()
    serializer_class = PingBackTransactionSerializer


class DeliveryTransactionViewset(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = DeliveryTransaction.objects.all()
    serializer_class = DeliveryTransactionSerializer


class RevenueTransactionViewset(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = RevenueTransaction.objects.all()
    serializer_class = RevenueTransactionSerializer


class LeadViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Lead.objects.all()
    serializer_class = LeadModelSerializer
