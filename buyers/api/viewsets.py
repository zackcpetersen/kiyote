import copy
import datetime

from rest_framework import viewsets, views
from rest_framework.authentication import SessionAuthentication, \
    TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from buyers.api.serializers import BuyerContractFormSerializer, BuyerContractSerializer, \
    BuyerContractStatusSerializer, OfferSerializer
from buyers.forms import BuyerContractCapsForm, BuyerContractCreateTextFieldForm, BuyerContractCreateOptionFieldForm, \
    BuyerContractDeleteFieldsForm, BuyerContractStatusForm
from buyers.models import Offer, BuyerContract
from caps.controllers import ContractCapsCalendarController
from contracts import constants as contract_constants
from forms.models import TextField, OptionField


class OfferViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows offers to be viewed.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Offer.objects.all()
    serializer_class = OfferSerializer


class BuyerContractViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows buyer contracts to be viewed.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = BuyerContract.objects.all()
    serializer_class = BuyerContractSerializer


class BuyerContractCalendar(ContractCapsCalendarController, views.APIView):
    def get(self, request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'buyer_contract': pk})
        form = BuyerContractCapsForm(data=data)
        if form.is_valid():
            buyer_contract = form.cleaned_data.get('buyer_contract')
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(buyer_contract, months, date)
            # need to add contract is_capped on this level - new serializer?
            return Response({"month_caps": serializer.data})

    def sold_leads_query(self, months, buyer_contract, date):
        day = BuyerContract.objects.get(
            pk=buyer_contract.pk).sold_leads_by_day_queryset(months, date)
        month = BuyerContract.objects.get(
            pk=buyer_contract.pk).sold_leads_by_month_queryset(months, date)

        day_leads = self.queryset_to_dict(day, ['sold_date', 'leads'])
        month_leads = self.queryset_to_dict(month, ['sold_date', 'leads'])

        return day_leads, month_leads


class BulkUpdateBuyerContractStatus(views.APIView):
    """
    API Endpoint to update Buyer Contract Status
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]

    def post(self, request):
        form = BuyerContractStatusForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            status = form.cleaned_data['status']
            contracts.update(status=status)
            serializer = BuyerContractStatusSerializer(contracts, many=True)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class ArchivedBuyerContracts(views.APIView):
    def get(self, request):
        archived_contracts = BuyerContract.objects.filter(
            status=contract_constants.STATUS_ARCHIVED)

        serializer = BuyerContractStatusSerializer(archived_contracts, many=True)

        return Response(status=200, data=serializer.data)


class CreateFormFields:
    def create_fields(self, form, field_model):
        contracts = form.cleaned_data['contracts']
        for contract in contracts:
            field_model.objects.create(
                base_field=form.cleaned_data['base_field'],
                form=contract.form,
                label=form.cleaned_data['label'],
                mapping=form.cleaned_data['mapping'],
                order=form.cleaned_data['order'],
                deliver=form.cleaned_data['deliver'],
                type=form.cleaned_data['type'])


class CreateBuyerContractFormTextFields(views.APIView):
    def post(self, request):
        form = BuyerContractCreateTextFieldForm(request.data)

        if form.is_valid():
            CreateFormFields().create_fields(form, TextField)
            serializer = BuyerContractFormSerializer(form.cleaned_data['contracts'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CreateBuyerContractFormOptionFields(views.APIView):
    def post(self, request):
        form = BuyerContractCreateOptionFieldForm(request.data)

        if form.is_valid():
            CreateFormFields().create_fields(form, OptionField)
            serializer = BuyerContractFormSerializer(form.cleaned_data['contracts'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class DeleteBuyerContractFormFields(views.APIView):
    def post(self, request):
        fields = request.data.get('fields')
        form = BuyerContractDeleteFieldsForm(request.data, fields=fields)

        if form.is_valid():
            contract = form.cleaned_data['contract']
            field_pks = form.cleaned_data['fields'].values('pk')
            contract.form.fields.filter(pk__in=field_pks).delete()
            serializer = BuyerContractFormSerializer(contract)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)
