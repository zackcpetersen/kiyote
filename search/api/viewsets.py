import copy
import json

from django.conf import settings
from django.db.models import Q
from rest_framework import views, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from buyers.models import BuyerContract, Offer
from contracts import constants as contract_constants
from integrations.models import ApiIntegrationContract
from kiyote.controllers.email_controller import EmailController
from kiyote.utils import dict_to_query_dict
from organizations.utils import is_tenant_paused
from search.api import serializers as search_serializers
from search.controllers.controllers import SearchController, TypeFormMappingController
from search.forms import CompleteOfferContentForm, SearchForm, ParentSearchGetForm
from search.models import InternalSearch, ParentSearch
from search.pagination import ParentSearchResultsSetPagination

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
# from integrations.controllers.leadhoop.controller import LeadHoopController
from search.forms import EducationOfferWhyForm, EmploymentOfferWhyForm, SearchEducationForm, SearchEmploymentForm


class SearchView(views.APIView):
    throttle_scope = 'search'

    def get(self, request):
        if is_tenant_paused(request):
            return is_tenant_paused(request)
        form = SearchForm(data=request.GET)
        if form.is_valid():
            # https://slimwiki.com/neutron-interactive/adding-a-vertical-to-protonv2
            vertical_form = self.get_vertical_form(form, contract_constants.VERTICAL_SEARCH_FORMS)
            if vertical_form.is_valid():
                controller = SearchController(vertical_form)
                response_data = controller.search()
                return Response(status=200, data=response_data)
            return Response(status=400, data=vertical_form.errors)
        return Response(status=400, data=form.errors)

    @staticmethod
    def get_vertical_form(form, vertical_forms):
        vertical_form_name = vertical_forms.get(form.cleaned_data['vertical'].name)
        vertical_form = eval(vertical_form_name)(data=form.data)
        return vertical_form


class CompleteOfferContent(views.APIView):
    def get(self, request):
        form = CompleteOfferContentForm(data=request.GET)
        if form.is_valid():
            offer = form.cleaned_data.get('offer_id')
            serializer = search_serializers.CompleteOfferContentSerializer(offer)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class ParentSearchViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = ParentSearch.objects.all()
    serializer_class = search_serializers.ParentSearchSerializer
    pagination_class = ParentSearchResultsSetPagination

    def list(self, request, *args, **kwargs):
        form = ParentSearchGetForm(data=request.GET)
        if form.is_valid():
            data = form.cleaned_data
            id_query = Q(id=data.get('id', {}).id) if data.get('id') else Q()
            date_query = Q(created_at__range=(data.get('start_date'), data.get('end_date')))
            campaign_query = Q(campaign=data.get('campaign')) if data.get('campaign') else Q()
            email_query = Q(search_params__email=data.get('email')) if data.get('email') else Q()

            queryset = ParentSearch.objects.filter(Q(id_query, date_query, campaign_query, email_query)).order_by('id')

            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = self.get_serializer(page, many=True)
                return self.get_paginated_response(serializer.data)

            serializer = self.get_serializer(queryset, many=True)
            return Response(serializer.data)
        return Response(status=400, data=form.errors)


class InternalSearchViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = InternalSearch.objects.all()
    serializer_class = search_serializers.InternalSearchSerializer


class SerializeExceptions:
    def serialize_exceptions(self, exceptions):
        # Recursive method to serialize exceptions
        if isinstance(exceptions, list):
            return [self.serialize_exceptions(x) for x in exceptions]
        elif isinstance(exceptions, dict):
            return {self.serialize_exceptions(key): self.serialize_exceptions(val) for key, val in exceptions.items()}
        elif isinstance(exceptions, int) and not isinstance(exceptions, bool):
            return exceptions
        elif isinstance(exceptions, BaseException):
            return '{}: {}'.format(exceptions.__class__.__name__, str(exceptions))
        else:
            return str(exceptions)


class OfferWhyView(SerializeExceptions, SearchView):
    permission_classes = [IsAdmin]

    def get(self, request):
        data = self.get_parent_search(request.GET) or request.GET
        # data can either be a str (custom error)
        # or a dict - if it is an error, return 400
        if not isinstance(data, dict):
            return Response(status=400, data=data)
        form = SearchForm(data=data)
        if form.is_valid():
            vertical_offer_why_form = self.get_vertical_form(form, contract_constants.VERTICAL_OFFER_WHY_FORMS)
            if vertical_offer_why_form.is_valid():
                controller = SearchController(vertical_offer_why_form)
                partner_vendable, internal_exceptions = controller.partner_vendable(
                    vertical_offer_why_form.cleaned_data.get('campaign').contract)

                internal_offers = Offer.objects.none()
                external_offers, external_exceptions = ApiIntegrationContract.objects.none(), []
                if partner_vendable:
                    buyer_contracts = self.find_buyers(vertical_offer_why_form)
                    internal_offers, internal_exceptions = controller.find_internal_offers(buyer_contracts,
                                                                                           exit_on_exception=False)
                    external_offers, external_exceptions = controller.find_api_offers()
                else:
                    internal_exceptions = {
                        'partner_contract': internal_exceptions,
                        'buyer_contract': [],
                        'offer_contract': [],
                        'product': []
                    }
                data = {
                    'partner_contract': vertical_offer_why_form.cleaned_data.get('campaign').contract,
                    'internal_offers': internal_offers,
                    'internal_exceptions': internal_exceptions,
                    'external_offers': external_offers,
                    'external_exceptions': external_exceptions
                }
                serializer = search_serializers.OfferWhySerializer(data)
                return Response(status=200, data=serializer.data)
            return Response(status=400, data=vertical_offer_why_form.errors)
        return Response(status=400, data=form.errors)

    def get_parent_search(self, request_params):
        parent_search_pk = request_params.get('parent_search')
        if parent_search_pk:
            parent_search, error = self.clean_parent_search(parent_search_pk)
            if error:
                return error
            if parent_search:
                return dict_to_query_dict({**request_params.dict(), **parent_search.search_params})
        return None

    @staticmethod
    def clean_parent_search(parent_search_pk):
        try:
            parent_search_pk = int(parent_search_pk)
        except ValueError:
            return None, 'parent_search must be an integer.'
        parent_search = ParentSearch.objects.filter(pk=parent_search_pk)
        if parent_search:
            return parent_search.first(), None
        return None, 'Invalid parent_search pk.'

    @staticmethod
    def find_buyers(form):
        # If specific offer_contracts are passed, only check those. Else start at the top and check everything
        check_offer_contracts = form.cleaned_data.get('offer_contracts')
        if check_offer_contracts:
            return BuyerContract.objects.filter(
                offer_contracts__in=check_offer_contracts,
                status=contract_constants.STATUS_ACTIVE)
        return BuyerContract.objects.filter(
            parent__isnull=True, status=contract_constants.STATUS_ACTIVE)


class TypeFormBaseView(SerializeExceptions, views.APIView):
    permission_classes = [AllowAny]

    def map_fields(self, request):
        controller = TypeFormMappingController(data=request.data)
        controller.map_fields()
        return controller


class TypeformSubmitView(TypeFormBaseView):
    def post(self, request):
        if is_tenant_paused(request):
            return is_tenant_paused(request)
        mapping_controller = self.map_fields(request)
        form = SearchEmploymentForm(mapping_controller.mapped_data)
        if form.is_valid():
            controller = SearchController(form)
            response_data = controller.search()
            email_subject = 'TypeForm Lead Results for {}'.format(form.cleaned_data.get('email'))
            if controller.internal_offers:
                content = search_serializers.ParentSearchSerializer(controller.parent_search).data
                EmailController.send_email(email_subject, json.dumps(content, indent=4),
                                           settings.TYPEFORM_EMAIL_RECIPIENTS)
            return Response(status=200, data=response_data)
        return Response(status=400, data=form.errors)


class TypeFormOfferWhyView(TypeFormBaseView):
    def post(self, request):
        mapping_controller = self.map_fields(request)
        form = SearchEmploymentForm(mapping_controller.mapped_data)
        if form.is_valid():
            controller = SearchController(form)
            buyer_contracts = OfferWhyView.find_buyers(form)
            internal_offers, internal_exceptions = controller.find_internal_offers(buyer_contracts,
                                                                                   exit_on_exception=False)
            response = {'internal_offers': internal_offers.values('id', 'name'),
                        'internal_exceptions': self.serialize_exceptions(internal_exceptions)}
            return Response(status=200, data=response)
        return Response(status=400, data=form.errors)
