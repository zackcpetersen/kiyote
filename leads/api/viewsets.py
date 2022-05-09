from django.core.exceptions import ValidationError
from django.db import IntegrityError
from rest_framework import mixins
from rest_framework import views, viewsets
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from accounts.permissions import IsAdmin
from leads.api import serializers as lead_serializers
from leads.constants import ALLOWED_BULK_UPDATE_LEAD_FIELDS
from leads.controllers import LeadCreationController, LeadStageController
from leads.exceptions import RegexPieceIntegrityError, SubmissionException, ValidateException
from leads.forms import FormattedOfferForm, LeadDirectSubmissionForm, LeadSubmitForm, ReasonMappingRegexPieceForm, RestartStagesForm, \
    LookupByPhoneForm, BulkUpdateLeadsForm
from leads import models as lead_models
from organizations.utils import is_tenant_paused
from search.api.serializers import SearchAPISerializer

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadhoop.controller import LeadHoopController


class BaseSubmissionView(views.APIView):
    def post(self, lead_controller, *args, **kwargs):
        stages_controller = LeadStageController(
            lead=lead_controller.lead,
            stages=lead_controller.synchronous_stage_order,
            async_stages=lead_controller.async_stage_order)
        successful, transactions = stages_controller.execute_stages()
        lead_controller.stage_status['successful'] = successful
        lead_controller.stage_status['transactions'] = transactions
        return Response(status=200, data=lead_controller.stage_status)


class SubmissionView(BaseSubmissionView):
    def post(self, request, *args, **kwargs):
        if is_tenant_paused(request):
            return is_tenant_paused(request)

        form = LeadSubmitForm(request.data)
        if form.is_valid():
            parent_search = form.cleaned_data['search_id']
            lead_controller = LeadCreationController(form=form, request=request, parent_search=parent_search)
            return super(SubmissionView, self).post(lead_controller=lead_controller)
        return Response(status=400, data=form.errors)


class DirectSubmissionView(BaseSubmissionView):
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        if is_tenant_paused(request):
            return is_tenant_paused(request)

        form = LeadDirectSubmissionForm(request.data)
        if form.is_valid():
            lead_controller = LeadCreationController(form=form, request=request,
                                                     campaign=form.cleaned_data.get('campaign'))
            return super(DirectSubmissionView, self).post(lead_controller=lead_controller)
        return Response(status=400, data=form.errors)


class FormattedOfferView(views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        form = FormattedOfferForm(request.GET)
        if form.is_valid():
            offer = form.cleaned_data.get('offer')
            serializer_formatted_data = {'id': 0, 'offers': offer}
            serializer = SearchAPISerializer(serializer_formatted_data)
            return Response(status=200, data=serializer.data.get('offers')[0])
        return Response(status=400, data=form.errors)


class RestartStagesView(views.APIView):
    def post(self, request):
        form = RestartStagesForm(request.data)
        if form.is_valid():
            synchronous_stages = form.cleaned_data.get('synchronous_stages')
            async_stages = form.cleaned_data.get('async_stages')
            if synchronous_stages or async_stages:
                stage_controller = LeadStageController(lead=form.cleaned_data['lead'],
                                                       stages=synchronous_stages,
                                                       async_stages=async_stages)
                stage_controller.execute_stages()
                data = {
                    'transactions': stage_controller.transaction_objects,
                    'async_stages': [stage[1] for stage in async_stages],
                    'transaction_group_uuid': stage_controller.transaction_group_uuid
                }
                serializer = lead_serializers.RestartStagesSerializer(data)
                return Response(status=200, data=serializer.data)
            return Response(status=409, data={'stages': 'Successful stages cannot be re-run!'})
        return Response(status=400, data=form.errors)


class LeadRetrieveUpdateViewSet(viewsets.GenericViewSet,
                                mixins.RetrieveModelMixin,
                                mixins.UpdateModelMixin):
    permission_classes = [IsAdmin]

    queryset = lead_models.Lead.objects.all().select_related(
        'campaign__contract__client',
        'campaign__contract__pricing_tier_group',
        'campaign__contract__channel',
        'offer__product__product_group__brand',
        'offer__product__product_group__campus',
        'offer__product__product_group__employmentlocation',
        'offer__contract__parent__client').prefetch_related(
        'transaction_set__deliverytransaction',
        'transaction_set__channeltransaction',
        'transaction_set__scoringtransaction',
        'transaction_set__duplicatetransaction',
        'transaction_set__geotransaction',
        'transaction_set__formtransaction',
        'transaction_set__captransaction',
        'transaction_set__suppressiontransaction',
        'transaction_set__buyergrouptransaction',
        'transaction_set__pingbacktransaction',
        'transaction_set__revenuetransaction',
        'transaction_set__testemailtransaction',
    )
    serializer_class = lead_serializers.LeadPageSerializer


class ReasonViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.Reason.objects.all()
    serializer_class = lead_serializers.ReasonSerializer


class RegexPieceViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.RegexPiece.objects.all()
    serializer_class = lead_serializers.RegexPieceSerializer


class ReasonMappingViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.ReasonMapping.objects.all()
    serializer_class = lead_serializers.ReasonMappingSerializer


class ReasonMappingRegexPieceView(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        form = ReasonMappingRegexPieceForm(data=request.data)
        if form.is_valid():
            reason = form.cleaned_data.get('reason')
            base_delivery = form.cleaned_data.get('base_delivery')
            reason_mapping = lead_models.ReasonMapping.objects.create(reason=reason,
                                                                      base_delivery=base_delivery)
            bulk_create_regex_pieces = form.cleaned_data.get('regex_pieces')

            for regex_piece in bulk_create_regex_pieces:
                regex_piece.reason_mapping = reason_mapping

            try:
                created = lead_models.RegexPiece.objects.bulk_create(bulk_create_regex_pieces)
            except IntegrityError as e:
                raise RegexPieceIntegrityError(str(e))
            reason_mapping.historic_deliveries()
            serializer = lead_serializers.ReasonMappingSerializer(reason_mapping)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class LookupByPhone(views.APIView):
    # TODO: Should add a new user type
    permission_classes = [AllowAny]

    def get(self, request):
        form = LookupByPhoneForm(request.GET)
        if form.is_valid():
            lead = lead_models.Lead.objects.filter(data__lead_data__phone=form.cleaned_data['phone']).order_by(
                'created_at').last()
            serializer = lead_serializers.LookUpByPhoneSerializer(lead)
            fusion_file_id = form.cleaned_data.get('fusion_file_id')
            if fusion_file_id:
                lead.data.update(fusion_file_id=fusion_file_id)
                lead.save()
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class BulkUpdateLeadView(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        form = BulkUpdateLeadsForm(request.data)
        if form.is_valid():
            queryset_leads = list(form.cleaned_data.get('leads'))
            leads = self.change_lead_fields(form.cleaned_data, queryset_leads)
            try:
                lead_models.Lead.objects.bulk_update(leads, fields=[name[0] for name in
                                                                    ALLOWED_BULK_UPDATE_LEAD_FIELDS])
                serializer = lead_serializers.BulkUpdateLeadSerializer(form.cleaned_data)
                return Response(status=200, data=serializer.data)
            except ValidationError as e:
                raise ValidateException(e)
        return Response(status=400, data=form.errors)

    @staticmethod
    def change_lead_fields(form_data, leads):
        # This method handles all the logic for what fields to update
        # Refer to signals in leads/models
        field = form_data.get('field')
        value = form_data.get('value')

        for lead in leads:
            setattr(lead, field, value)

            if field == 'sold_at':
                setattr(lead, 'reason', None)
                setattr(lead, 'returned_at', None)
                setattr(lead, 'rejected_at', None)
            elif field == 'offer' or field == 'api_contract':
                setattr(lead, 'revenue', lead.get_revenue())
            elif field == 'returned_at':
                setattr(lead, 'sold_at', None)
                setattr(lead, 'rejected_at', None)
                setattr(lead, 'revenue', 0)
            lead.calculate_rev_margin_payout(save=False)
        return leads


class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.Transaction.objects.all()
    serializer_class = lead_serializers.TransactionRelatedField

    def list(self, request, *args, **kwargs):
        queryset = lead_models.Transaction.objects.filter(group_uuid=request.GET.get('group_uuid'))
        serializer = lead_serializers.TransactionRelatedField(queryset, many=True)
        return Response(serializer.data)


class ChannelTransactionViewset(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.ChannelTransaction.objects.all()
    serializer_class = lead_serializers.ChannelTransactionSerializer


class DuplicateTransactionViewset(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.DuplicateTransaction.objects.all()
    serializer_class = lead_serializers.DuplicateTransactionSerializer


class GeoTransactionViewset(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.GeoTransaction.objects.all()
    serializer_class = lead_serializers.GeoTransactionSerializer


class FormTransactionViewset(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.FormTransaction.objects.all()
    serializer_class = lead_serializers.FormTransactionSerializer


class CapTransactionViewset(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.CapTransaction.objects.all()
    serializer_class = lead_serializers.CapTransactionSerializer


class SuppressionTransactionViewset(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.SuppressionTransaction.objects.all()
    serializer_class = lead_serializers.SuppressionTransactionSerializer


class BuyerGroupTransactionViewset(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.BuyerGroupTransaction.objects.all()
    serializer_class = lead_serializers.BuyerGroupTransactionSerializer


class PingBackTransactionViewset(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.PingBackTransaction.objects.all()
    serializer_class = lead_serializers.PingBackTransactionSerializer


class DeliveryTransactionViewset(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.DeliveryTransaction.objects.all()
    serializer_class = lead_serializers.DeliveryTransactionSerializer


class RevenueTransactionViewset(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.RevenueTransaction.objects.all()
    serializer_class = lead_serializers.RevenueTransactionSerializer


class TestLeadTransactionViewset(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.TestEmailTransaction.objects.all()
    serializer_class = lead_serializers.TestEmailTransactionSerializer


class LeadCommentViewset(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = lead_models.LeadComment.objects.all()
    serializer_class = lead_serializers.LeadCommentSerializer
