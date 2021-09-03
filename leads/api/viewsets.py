from rest_framework import mixins
from rest_framework import views, viewsets
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from leads.api.serializers import LeadPageSerializer, ReasonSerializer, RegexPieceSerializer, ReasonMappingSerializer, \
    TransactionSerializer, LeadSerializer, ChannelTransactionSerializer, DuplicateTransactionSerializer, \
    GeoTransactionSerializer, FormTransactionSerializer, CapTransactionSerializer, SuppressionTransactionSerializer, \
    BuyerGroupTransactionSerializer, PingBackTransactionSerializer, DeliveryTransactionSerializer, \
    RevenueTransactionSerializer
from leads.controllers import LeadCreationController, LeadStageController
from leads.forms import LeadDirectSubmissionForm, LeadSubmitForm
from leads.models import Lead, Reason, RegexPiece, ReasonMapping, Transaction, ChannelTransaction,\
    DuplicateTransaction, GeoTransaction, FormTransaction, CapTransaction, SuppressionTransaction,\
    BuyerGroupTransaction, PingBackTransaction, DeliveryTransaction, RevenueTransaction

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadhoop.controller import LeadHoopController


class BaseSubmissionView(views.APIView):
    def post(self, lead_controller, *args, **kwargs):
        stages_controller = LeadStageController(lead=lead_controller.lead, stages=lead_controller.stage_order)
        successful = stages_controller.execute_stages(False)
        lead_controller.stage_status['successful'] = successful
        return Response(status=200, data=lead_controller.stage_status)


class SubmissionView(BaseSubmissionView):
    def post(self, request, *args, **kwargs):
        form = LeadSubmitForm(request.data)
        if form.is_valid():
            parent_search = form.cleaned_data['search_id']
            lead_controller = LeadCreationController(form=form, request=request, parent_search=parent_search)
            return super(SubmissionView, self).post(lead_controller=lead_controller)
        return Response(status=400, data=form.errors)


class DirectSubmissionView(BaseSubmissionView):
    def post(self, request, *args, **kwargs):
        form = LeadDirectSubmissionForm(request.data)
        if form.is_valid():
            lead_controller = LeadCreationController(form=form, request=request,
                                                     campaign=form.cleaned_data.get('campaign'))
            return super(DirectSubmissionView, self).post(lead_controller=lead_controller)
        return Response(status=400, data=form.errors)


class LeadRetrieveUpdateViewSet(viewsets.GenericViewSet,
                                mixins.RetrieveModelMixin,
                                mixins.UpdateModelMixin):
    permission_classes = [IsAdmin]

    queryset = Lead.objects.all().select_related(
        'campaign__contract__client',
        'campaign__contract__pricing_tier_group',
        'campaign__contract__channel',
        'offer__product__product_group__brand',
        'offer__product__product_group__campus',
        'offer__contract__parent__client')
    serializer_class = LeadPageSerializer


class ReasonViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]
    
    queryset = Reason.objects.all()
    serializer_class = ReasonSerializer


class RegexPieceViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = RegexPiece.objects.all()
    serializer_class = RegexPieceSerializer


class ReasonMappingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = ReasonMapping.objects.all()
    serializer_class = ReasonMappingSerializer


class TransactionViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = Transaction.objects.all()
    serializer_class = TransactionSerializer

    def list(self, request, *args, **kwargs):
        queryset = Transaction.objects.filter(group_uuid=request.GET.get('group_uuid'))
        serializer = TransactionSerializer(queryset, many=True)
        return Response(serializer.data)


class ChannelTransactionViewset(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = ChannelTransaction.objects.all()
    serializer_class = ChannelTransactionSerializer


class DuplicateTransactionViewset(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = DuplicateTransaction.objects.all()
    serializer_class = DuplicateTransactionSerializer


class GeoTransactionViewset(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = GeoTransaction.objects.all()
    serializer_class = GeoTransactionSerializer


class FormTransactionViewset(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = FormTransaction.objects.all()
    serializer_class = FormTransactionSerializer


class CapTransactionViewset(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = CapTransaction.objects.all()
    serializer_class = CapTransactionSerializer


class SuppressionTransactionViewset(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = SuppressionTransaction.objects.all()
    serializer_class = SuppressionTransactionSerializer


class BuyerGroupTransactionViewset(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = BuyerGroupTransaction.objects.all()
    serializer_class = BuyerGroupTransactionSerializer


class PingBackTransactionViewset(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = PingBackTransaction.objects.all()
    serializer_class = PingBackTransactionSerializer


class DeliveryTransactionViewset(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = DeliveryTransaction.objects.all()
    serializer_class = DeliveryTransactionSerializer


class RevenueTransactionViewset(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = RevenueTransaction.objects.all()
    serializer_class = RevenueTransactionSerializer


class LeadViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
