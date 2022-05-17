import calendar
import pytz

from datetime import datetime, timedelta, time

from django.db.models import Q
from elasticsearch_dsl import MultiSearch, Search, Range
from buyers import constants as buyer_constants
from contracts import constants as contract_constants
from leads.models import Lead

# Elastic Imports
from buyers.documents import BuyerContractDocument
from caps.documents import DayCapDocument
from caps.documents import MonthCapDocument
from contracts.documents import ContractRelationDocument
from leads.documents import LeadDocument
from partners.documents import ChannelDocument


class ElasticSearchController:
    def __init__(self, form, sift_controller):
        self.sift_controller = sift_controller(form)
        self.form = form.cleaned_data
        self.partner_contract = self.form['campaign'].contract
        self.email = self.form['email']
        self.postal_code = self.form['postal_code'].code
        self.buyer_document = BuyerContractDocument()
        self.date = datetime.now()
        self.buyer_contracts = []

    def search(self):
        self.find_vendable_buyer_contracts()
        offer_contracts = self.temp_find_vendable_offer_contracts()

        return offer_contracts

    def find_vendable_buyer_contracts(self):
        # Database channel and rpl check takes 00.955403, this takes 00.030126
        # Normal Suppression check takes 01.043948, this took 00.004561
        # Normal is_capped check takes 01.455497, this took 00.030257

        self.buyer_contracts = self.channel_rpl_vendable()

        checks_list = [self.suppressed_vendable, self.caps_vendable, self.sister_vendable, self.buyer_group_vendable,
                       self.locations_vendable, self.contract_relation_caps_vendable]
        for check in checks_list:
            if self.buyer_contracts:
                check()
            else:
                break

    def temp_find_vendable_offer_contracts(self):
        # TODO: want to create offer contract checks in elastic eventually but for now will use sift check
        buyer_ids = [contract.id for contract in self.buyer_contracts]
        offer_contracts = self.sift_controller.sift_offer_contracts(buyer_ids).distinct()

        return offer_contracts

    def channel_rpl_vendable(self):
        # get all contracts that have a channel with this partner
        channel_search = ChannelDocument.search().filter("match", partnercontract_set__id=self.partner_contract.id)
        contracts_in_channel = []
        for hit in channel_search:
            for contract in hit.buyercontract_set:
                if self.partner_contract.minimum_rpl:
                    if contract.rpl >= self.partner_contract.minimum_rpl:
                        contracts_in_channel.append(contract['id'])
                else:
                    contracts_in_channel.append(contract['id'])
        # minimum_rpl vendability check and status check
        possible_buyers = self.buyer_document.search().filter('terms', id=contracts_in_channel).filter("match",
                                                                                                       status=contract_constants.STATUS_ACTIVE).execute().hits
        descendants = self.buyer_document.get_descendants(possible_buyers)
        return descendants

    def suppressed_vendable(self):
        query = self.buyer_document.build_query(contracts=self.buyer_contracts,
                                                extra_fields={'partner_contract__id': self.partner_contract.id,
                                                              'suppressed': True},
                                                path='buyer_contract__id')
        suppressed_search = ContractRelationDocument.search().query(query).source(
            {'includes': ['buyer_contract.id']}).execute()

        suppressed_contracts = [hit['buyer_contract']['id'] for hit in suppressed_search]
        suppressed_filter = [contract for contract in self.buyer_contracts if contract['id'] in suppressed_contracts]

        self.buyer_contracts = self.buyer_document.filter_descendants(self.buyer_contracts, suppressed_filter)

    def caps_vendable(self):
        month_lead_search, day_lead_search, month_cap_search, day_cap_search = self.build_caps_multi_search()

        capped_contracts = self.capped_month_or_day(month_cap_search, month_lead_search)
        capped_contracts.extend(self.capped_month_or_day(day_cap_search, day_lead_search))

        self.buyer_contracts = self.buyer_document.filter_descendants(self.buyer_contracts, capped_contracts)

    def sister_vendable(self):
        # Sister brand check
        sister_brand_form_data = list(
            self.form.get('exclude_sister_brands_by_offer_id').values_list('id', flat=True)) if self.form.get(
            'exclude_sister_brands_by_offer_id') else []
        leads_with_offer = list(
            Lead.objects.filter(data__lead_data__email=self.email, offer__pk__in=sister_brand_form_data).values_list(
                'offer__pk', flat=True))
        leads_with_offer.extend(sister_brand_form_data)
        if leads_with_offer:
            sister_brand_check = Q(offer_contracts__offer__pk__in=leads_with_offer)
            doc_to_queryset = BuyerContractDocument(**self.buyer_contracts[0].to_dict()).get_queryset().filter(
                sister_brand_check).distinct().values_list(
                'id', flat=True)
            self.buyer_contracts = self.buyer_document.filter_by_id(self.buyer_contracts, doc_to_queryset)

    def buyer_group_vendable(self):
        top_level_multi_search = MultiSearch(index='buyer_contracts')

        # Get Contracts with buyer_groups
        for contract in self.buyer_contracts:
            # gets the highest level contract with a buyer_group
            top_level_multi_search = top_level_multi_search.add(
                BuyerContractDocument(**contract.to_dict()).get_ancestors(execute=False).filter("exists",
                                                                                                field="buyer_group"))

        top_results = top_level_multi_search.execute()
        contracts_to_filter, buyer_group_results = self.build_buyer_group_multi_search(top_results)

        if buyer_group_results:
            existing_leads = self.get_leads_in_buyer_group_search(buyer_group_results)
            for index, result in enumerate(existing_leads):
                # If no result, remove contract from list to be filtered
                if not result:
                    contracts_to_filter.pop(index)
            self.buyer_contracts = self.buyer_document.filter_descendants(self.buyer_contracts, contracts_to_filter)

    def locations_vendable(self):
        # Using the locations_vendable check from the sift_controller
        doc_to_queryset = BuyerContractDocument(**self.buyer_contracts[0].to_dict()).get_queryset().filter(
            geo__locations__isnull=False).distinct()

        if doc_to_queryset:
            geo_code_check = (
                    Q(geo__locations__code=self.postal_code) | Q(offer_contracts__geo__locations__code=self.postal_code)
            )
            geo_sifted = doc_to_queryset.filter(geo_code_check)

            # This removes descendants that don't have the geo and aren't inheriting
            geo_descendants = geo_sifted.get_descendants().filter(inherit_geos=False).exclude(geo_code_check)
            if geo_descendants:
                inherit_off_no_geo_descendants = geo_descendants.get_descendants(include_self=True).exclude(
                    geo_code_check).values_list('id', flat=True)
                self.buyer_contracts = self.buyer_document.filter_by_id(self.buyer_contracts,
                                                                        inherit_off_no_geo_descendants)

    def contract_relation_caps_vendable(self):
        month_lead_search, day_lead_search, month_cap_search, day_cap_search, contracts_with_relation = self.build_caps_multi_search(
            contract_relations=True)
        if contracts_with_relation:
            capped_contracts = self.capped_month_or_day(month_cap_search, month_lead_search, contracts_with_relation)
            capped_contracts.extend(self.capped_month_or_day(day_cap_search, day_lead_search, contracts_with_relation))

            self.buyer_contracts = self.buyer_document.filter_by_id(self.buyer_contracts, capped_contracts)

    def build_buyer_group_multi_search(self, contracts_with_group):
        """
        Takes in a list of top level contracts with a buyer_group and returns a list of contracts_to_filter on and
        each contract in the buyer_groups from those top level contracts

        :param contracts_with_group: (elastic multi_search instance) a list of top level contracts with a buyer_group field

        :return a list of contracts to filter on and the buyer_group results
        """
        bg_multi_search = MultiSearch(index='buyer_contracts')
        contracts_to_filter = []

        for response in contracts_with_group:
            if response.hits:
                search_query = BuyerContractDocument.search().query("match", buyer_group__id=response[0].buyer_group.id)
                if search_query not in bg_multi_search:
                    contracts_to_filter.append(response[0])
                    bg_multi_search = bg_multi_search.add(search_query)
        return contracts_to_filter, bg_multi_search.execute() if contracts_to_filter else []

    def get_leads_in_buyer_group_search(self, multi_search_results):
        lead_multi_search = MultiSearch(index='leads')
        sold_filter = {"gte": datetime.now(tz=pytz.UTC) - timedelta(
            days=buyer_constants.BUYER_GROUP_DAYS)}
        for result in multi_search_results:
            offer_ids = self.buyer_document.get_offers_query(contracts=result)
            lead_multi_search = lead_multi_search.add(
                LeadDocument.search().query(offer_ids).query("match", data__lead_data__email=self.email).query("range",
                                                                                                               sold_at=sold_filter)
            )

        return lead_multi_search.execute()

    def capped_month_or_day(self, cap_multi_search, lead_multi_search, contracts_with_relation=None):
        capped_contracts = []
        responses = cap_multi_search.execute()
        for index, response in enumerate(responses):
            if response.hits:
                month_limit = response.hits[0].limit
                leads_sold = lead_multi_search[index].count()
                if leads_sold >= month_limit:
                    if contracts_with_relation:
                        capped_contracts.append(contracts_with_relation[index].buyer_contract.id)
                    else:
                        capped_contracts.append(self.buyer_contracts[index])
        return capped_contracts

    def build_caps_multi_search(self, contract_relations=False):
        # Builds caps search for caps check, or contract_relations_caps check
        month_start = datetime(day=1, month=self.date.month, year=self.date.year)
        month_end = datetime(day=calendar.monthrange(self.date.year, self.date.month)[1], month=self.date.month,
                             year=self.date.year)
        day_start = datetime.combine(self.date, time.min)
        day_end = datetime.combine(self.date, time.max)

        month_filter = {"gte": month_start, "lte": month_end}
        day_filter = {"gte": day_start, "lte": day_end}

        ml_multi_search = MultiSearch(index='leads')
        dl_multi_search = MultiSearch(index='leads')
        mc_multi_search = MultiSearch(index='month_caps')
        dc_multi_search = MultiSearch(index='day_caps')

        if contract_relations:
            query = self.buyer_document.build_query(contracts=self.buyer_contracts,
                                                    extra_fields={'partner_contract__id': self.partner_contract.id},
                                                    path='buyer_contract__id')
            contracts_with_relation = ContractRelationDocument.search().query(query).execute()
            for hit in contracts_with_relation:
                buyer_contract = BuyerContractDocument.search().query("match", id=hit.buyer_contract.id).execute()[0]
                offer_id_query = self.buyer_document.get_offers_query(contracts=BuyerContractDocument(**buyer_contract.to_dict()).get_descendants())
                ml_multi_search = ml_multi_search.add(
                    LeadDocument.search().query(offer_id_query).query("range", sold_at=month_filter))
                dl_multi_search = dl_multi_search.add(
                    LeadDocument.search().query(offer_id_query).query("range", sold_at=day_filter))
                mc_multi_search = mc_multi_search.add(
                    MonthCapDocument.search().query('match', parent__id=hit.caps).query("range", date=month_filter))
                dc_multi_search = dc_multi_search.add(
                    DayCapDocument.search().query('match', parent__id=hit.caps).query("range", date=day_filter))
            return ml_multi_search, dl_multi_search, mc_multi_search, dc_multi_search, contracts_with_relation
        else:
            for contract in self.buyer_contracts:
                offer_id_query = BuyerContractDocument(**contract.to_dict()).get_offers_query()
                ml_multi_search = ml_multi_search.add(
                    LeadDocument.search().query(offer_id_query).query("range", sold_at=month_filter))
                dl_multi_search = dl_multi_search.add(
                    LeadDocument.search().query(offer_id_query).query("range", sold_at=day_filter))
                mc_multi_search = mc_multi_search.add(
                    MonthCapDocument.search().query('match', parent__id=contract.caps).query("range",
                                                                                             date=month_filter))
                dc_multi_search = dc_multi_search.add(
                    DayCapDocument.search().query('match', parent__id=contract.caps).query("range", date=day_filter))
        return ml_multi_search, dl_multi_search, mc_multi_search, dc_multi_search,
