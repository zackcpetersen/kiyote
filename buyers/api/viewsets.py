import copy
import datetime

from django.db.models import F
from rest_framework import viewsets, views
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from buyers import forms as buyer_forms
from buyers.api.serializers import BuyerContractSerializer, \
    BuyerContractStatusSerializer, BuyerGroupSerializer, OfferSerializer, \
    OfferContractBaseSerializer, OfferContractSerializer, OfferContractStatusSerializer, \
    FpiBuyerSerializer, PortalSerializer
from buyers.models import BuyerContract, BuyerGroup, Offer, \
    OfferContract, Portal
from buyers.preprocessors import BUYER_PREPROCESSORS
from buyers.response_parsers import BUYER_RESPONSE_PARSERS
from caps.controllers import ContractCapsCalendarController
from contracts import constants as contract_constants
from forms import models as form_models
from leads.forms import LeadDirectSubmissionForm
from neutron.controllers.csv_controller import GenerateCSVController
from neutron.views import ConstantsApiView
from organizations.models import Domain


class OfferViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows offers to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = Offer.objects.all()
    serializer_class = OfferSerializer


class BuyerProductOfferContract(views.APIView):
    def post(self, request):
        from partners.models import PartnerContract
        from contracts.models import ContractRelation
        from clients.models import Client

        self.client = Client.objects.create(name='BClient', slug='illin')
        bc = BuyerContract.objects.create(client=self.client,
            name='UEI',
            rpl=10,
            status='active')
        bc1 = BuyerContract.objects.create(client=self.client,
                                          name='another name',
                                          rpl=10,
                                          status='active',
                                          parent=bc)
        pc = PartnerContract.objects.create(client=self.client, name='Meatheads United')
        cr = ContractRelation.objects.create(partner_contract=pc, buyer_contract=bc1, suppressed=True)
        is_suppressed = bc1.is_suppressed(pc)
        ContractRelation.objects.last().delete()
        PartnerContract.objects.last().delete()
        BuyerContract.objects.last().delete()
        BuyerContract.objects.last().delete()
        Client.objects.last().delete()
        return Response(status=200, data={})


    def get(self, request):
        form = buyer_forms.BuyerProductOfferContractForm(request.GET)
        if form.is_valid():
            offer_contracts = form.cleaned_data.get('offer_contracts')
            serializer = OfferContractBaseSerializer(offer_contracts, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class OfferContractViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows offer contracts to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = OfferContract.objects.all().select_related('parent__client', 'offer').prefetch_related('tags', 'watched_by', 'caps__monthcap_set',
                                                            'caps__daycap_set', 'form__injected_fields', 'form__additional_form_content',
                                                            'form__buyercontract', 'form__partnercontract', 'form__apiintegrationcontract', 'form__fields', )
    serializer_class = OfferContractSerializer


class BuyerContractViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows buyer contracts to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = BuyerContract.objects.all()
    serializer_class = BuyerContractSerializer


class BuyerGroupViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BuyerGroups to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = BuyerGroup.objects.all()
    serializer_class = BuyerGroupSerializer


class BuyerContractCalendar(ContractCapsCalendarController, views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'buyer_contract': pk})
        form = buyer_forms.BuyerContractCapsForm(data=data)
        if form.is_valid():
            buyer_contract = form.cleaned_data.get('buyer_contract')
            caps_pk = buyer_contract.caps.pk
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(buyer_contract, caps_pk, months, date)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def sold_leads_query(self, months, buyer_contract, date):
        day = buyer_contract.sold_leads_by_day_queryset(months, date)
        month = buyer_contract.sold_leads_by_month_queryset(months, date)

        day_leads_sold = self.queryset_to_dict(day, ['sold_date', 'sold'])
        month_leads_sold = self.queryset_to_dict(month, ['sold_date', 'sold'])

        return day_leads_sold, month_leads_sold


class OfferContractCalendar(ContractCapsCalendarController, views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'offer_contract': pk})
        form = buyer_forms.OfferContractCapsForm(data=data)
        if form.is_valid():
            offer_contract = form.cleaned_data['offer_contract']
            caps_pk = offer_contract.caps.pk
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(offer_contract, caps_pk, months, date)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def sold_leads_query(self, months, offer_contract, date):
        day = offer_contract.sold_leads_by_day_queryset(months, date)
        month = offer_contract.sold_leads_by_month_queryset(months, date)

        day_leads = self.queryset_to_dict(day, ['sold_date', 'sold'])
        month_leads = self.queryset_to_dict(month, ['sold_date', 'sold'])

        return day_leads, month_leads


class BulkUpdateBuyerContractStatus(views.APIView):
    """
    API Endpoint to update Buyer Contract Status
    """
    permission_classes = [IsAdmin]

    def post(self, request):
        form = buyer_forms.BuyerContractStatusForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            status = form.cleaned_data['status']
            contracts.update(status=status)
            serializer = BuyerContractStatusSerializer(contracts, many=True)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class ArchivedBuyerContracts(views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        archived_contracts = BuyerContract.objects.filter(
            status=contract_constants.STATUS_ARCHIVED)

        serializer = BuyerContractStatusSerializer(archived_contracts,
                                                   many=True)

        return Response(status=200, data=serializer.data)


class ScheduleBuyerContract(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        form = buyer_forms.ScheduleBuyerContractForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            contracts.update(activate_at=form.cleaned_data['start'],
                             status=contract_constants.STATUS_PAUSED)
            serializer = BuyerContractStatusSerializer(contracts, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class BulkUpdateOfferContractStatus(views.APIView):
    """
    API Endpoint to update Offer Contract Status
    """
    permission_classes = [IsAdmin]

    def post(self, request):
        form = buyer_forms.OfferContractStatusForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            status = form.cleaned_data['status']
            contracts.update(status=status)
            serializer = OfferContractStatusSerializer(contracts, many=True)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class ArchivedOfferContracts(views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        archived_contracts = OfferContract.objects.filter(
            status=contract_constants.STATUS_ARCHIVED)

        serializer = OfferContractStatusSerializer(archived_contracts,
                                                   many=True)

        return Response(status=200, data=serializer.data)


class ScheduleOfferContract(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        form = buyer_forms.ScheduleOfferContractForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            contracts.update(activate_at=form.cleaned_data['start'],
                             status=contract_constants.STATUS_PAUSED)
            serializer = OfferContractStatusSerializer(contracts, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class FpiDownloadView(views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        form = buyer_forms.BuyerContractFpiForm(request.GET)
        if form.is_valid():
            contract_fields = []
            for contract in form.cleaned_data['descendant_contracts']:
                # Cannot call values() here because of 'active' and 'paused' custom properties
                active_offer_contracts = [offer_contract.pk for offer_contract in
                                          contract.offer_contracts.all() if
                                          offer_contract.active or offer_contract.paused]
                fields_and_locations = {
                    'contract_name': contract.name,
                    'buyer_contract_fields': self.format_fields(
                        contract.inherited_fields,
                        offer_contracts=active_offer_contracts),
                    'buyer_contract_locations': list(contract.inherited_locations.values_list('code', flat=True)),
                    'offer_contract_fields': self.format_fields(self.offer_contract_fields(contract)),
                    'offer_contracts': self.offer_values(contract),
                }
                contract_fields.append(fields_and_locations)

            serializer = FpiBuyerSerializer(contract_fields, many=True)
            if form.cleaned_data.get('csv_download'):
                return self.fpi_csv(contract_fields, form.cleaned_data.get('contract'))
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def offer_values(self, contract):
        offers = []
        for offer_contract in contract.offer_contracts.all().select_related(
                'offer__product__product_group__brand'):
            # Cannot call values() here because of 'active' and inherited_status custom properties
            if offer_contract.active:
                offer = offer_contract.offer
                offer_values = {
                    'offer_contract_id': offer_contract.id,
                    'product': offer.product.name,
                    'brand': offer.product.product_group.brand.name,
                    'vertical': offer.contract.parent.vertical,
                    'status': offer.contract.inherited_status,
                    'locations': None
                }
                locations = offer_contract.geo.locations
                if locations.exists():
                    offer_values['locations'] = list(locations.values_list('code', flat=True))
                offers.append(offer_values)
        return offers

    def offer_contract_fields(self, contract):
        offer_contract_fields = form_models.Field.objects.none()
        for offer_contract in contract.offer_contracts.all().prefetch_related('form__fields'):
            if offer_contract.active:
                if offer_contract.form:
                    offer_contract_fields |= offer_contract.form.fields.all()
        return offer_contract_fields

    @staticmethod
    def format_fields(fields, offer_contracts=None):
        formatted_fields = []
        for field in fields:
            type_field = field.get_type_field
            if not isinstance(type_field, form_models.HiddenField):
                offer_contracts = [field.form.offercontract.pk] if hasattr(
                    field.form, 'offercontract') else offer_contracts
                field_values = {
                    'id': type_field.id,
                    'label': type_field.label,
                    'mapping': type_field.mapping,
                    'name (submit field)': type_field.base_field.name,
                    'type': type_field.type,
                    'requried': type_field.required,
                    'offer_contract_ids': offer_contracts,
                    'options': None
                }
                if isinstance(type_field, form_models.OptionField):
                    field_values['multi_select'] = type_field.multi_select
                    field_values['options'] = list(type_field.options.filter(hide=False).values(
                        'label', 'mapping', will_reject=F('scrub')))
                elif isinstance(type_field, form_models.BooleanField):
                    field_values['options'] = [('true', True), ('false', False)]
                formatted_fields.append(field_values)
        return formatted_fields

    @staticmethod
    def format_required_fields():
        form = LeadDirectSubmissionForm()
        form_fields = form.fields.keys()
        return ['Required Fields for all submits:'] + list(form_fields)

    def fpi_csv(self, contract_fields, contract):
        # TODO domain may have to change
        required_fields = self.format_required_fields()
        posting_url = '{}/api/direct-submit/'.format(Domain.objects.get(is_primary=True).domain)
        rows = [['Post URL', posting_url], [''],
                ['Please request campaign code from account executive'], [''],
                required_fields, ['']]
        for fields_and_locations in contract_fields:
            for header, items in fields_and_locations.items():
                if items:
                    rows.append([header])
                    row = list(items[0].keys()) if isinstance(items[0], dict) else [items]
                    rows.append(row)
                    for item in items:
                        if isinstance(item, dict):
                            rows.append(list(item.values()))
                    rows.append([''])
            rows.append([''])

        filename = 'FPI Download - {}'.format(contract.name)
        controller = GenerateCSVController(headers=[filename], rows=rows, filename=filename)
        return controller.create_csv()


class BuyerResponseParserView(ConstantsApiView):
    def get(self, request):
        return self.format_constants(BUYER_RESPONSE_PARSERS)


class BuyerPreprocessorView(ConstantsApiView):
    def get(self, request):
        return self.format_constants(BUYER_PREPROCESSORS)


class PortalViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows portals to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = Portal.objects.all().order_by('-created_at')
    serializer_class = PortalSerializer
