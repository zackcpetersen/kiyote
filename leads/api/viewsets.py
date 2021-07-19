import copy

from rest_framework.authentication import SessionAuthentication, TokenAuthentication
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
    TransactionSerializer, LeadSerializer, ChannelTransactionSerializer, DuplicateTransactionSerializer, \
    GeoTransactionSerializer, FormTransactionSerializer, CapTransactionSerializer, SuppressionTransactionSerializer, \
    BuyerGroupTransactionSerializer, PingBackTransactionSerializer, DeliveryTransactionSerializer, \
    RevenueTransactionSerializer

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
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        form = LeadSubmitForm(request.data)
        if form.is_valid():
            parent_search = form.cleaned_data['search_id']
            external_search = form.cleaned_data.get('external_search')
            if external_search:
                return self.submit_external(external_search, parent_search, form, request)
            return self.submit_internal(parent_search, form, request)
        return Response(status=400, data=form.errors)

    @staticmethod
    def submit_external(external_search, parent_search, form, request):
        params = external_search.offer_hashes.get(form.cleaned_data['offer_hash'])
        request_data = copy.deepcopy(request.data)

        # Removing fields not in one of our forms - assuming they belong in external submit
        [request_data.pop(key) for key in form.cleaned_data.keys() if key in request_data]
        params.update(request_data)
        controller = eval(external_search.integration.api_name.controller)(
            fields=params, integration=external_search.integration.api_name, search=False)

        if controller.successful:
            lead_data = {**parent_search.search_params, **request_data}
            lead = Lead.objects.create(
                api_contract=external_search.integration.contract,
                campaign=parent_search.campaign,
                data=lead_data)
            external_search.lead = lead
            external_search.save()

            controller.create_delivery_transaction(lead)
        return Response(status=200, data=controller.parsed_response)

    @staticmethod
    def submit_internal(parent_search, form, request):
        offer_form = form.cleaned_data['offer'].contract.form.generate(request.data)
        if offer_form.is_valid():
            campaign = parent_search.campaign
            lead_data = {**parent_search.search_params,
                         **offer_form.cleaned_data}
            lead = Lead.objects.create(
                offer=form.cleaned_data['offer'],
                campaign=campaign,
                data=lead_data)

            # TODO change to synchronous stages only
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
    serializer_class = SuppressionTransactionSerializer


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
    serializer_class = LeadSerializer
