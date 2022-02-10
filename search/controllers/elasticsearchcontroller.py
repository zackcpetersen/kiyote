import calendar
import pytz

from datetime import datetime, timedelta, time

from django.db.models import Q
from elasticsearch_dsl import MultiSearch, Search, Range
from buyers import constants as buyer_constants
from contracts import constants as contract_constants

# Elastic Imports
from buyers.documents import BuyerContractDocument
from contracts.documents import ContractRelationDocument
from leads.documents import LeadDocument
from partners.documents import ChannelDocument


class ElasticSearchController:
    def __init__(self, form):
        self.form = form.cleaned_data
        self.partner_contract = self.form['campaign'].contract
        self.email = self.form['email']
        self.postal_code = self.form['postal_code'].code
        self.buyer_document = BuyerContractDocument()
        self.date = datetime.now()
        self.buyer_contracts = []

    def search(self):
        buyer_contracts = self.find_vendable_buyer_contracts()

    def find_vendable_buyer_contracts(self):
        # TODO: Checks still needed Contract Relation Caps - Sister Brand - Has Location
        # Checks done - channel, suppressed, minimum rpl, caps, buyer_group

        # Database channel and rpl check takes 00.955403, this takes 00.030126
        self.buyer_contracts = self.channel_rpl_vendable()
        # Normal Suppression check takes 01.043948, this took 00.004561
        self.suppressed_vendable()
        # Normal is_capped check takes 01.455497, this took 00.030257
        self.caps_vendable()
        self.buyer_group_vendable()

        self.locations_vendable()

        query_set_contracts = self.buyer_contracts[0].get_queryset()
        contracts_remaining = []
        # for contract in query_set_contracts:
        #     svendable, exception = contract.is_sister_brand(self.form)
        #     lvendable, exception = contract.has_location(self.postal_code)
        #     sfvendable, exception = contract.search_form_is_valid(self.form, False)
        #     if not svendable and lvendable and sfvendable:
        #         contracts_remaining.append(contract)
        return contracts_remaining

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

    def buyer_group_vendable(self):
        top_level_multi_search = MultiSearch(index='buyer_contracts')

        # Get Contracts with buyer_groups
        for contract in self.buyer_contracts:
            # gets the highest level contract with a buyer_group
            top_level_multi_search = top_level_multi_search.add(
                contract.get_ancestors(execute=False).filter("exists", field="buyer_group"))

        top_results = top_level_multi_search.execute()
        contracts_to_filter, buyer_group_results = self.build_buyer_group_multi_search(top_results)

        existing_leads = self.get_leads_in_buyer_group_search(buyer_group_results)
        for index, result in enumerate(existing_leads):
            # If no result, remove contract from list to be filtered
            if not result:
                contracts_to_filter.pop(index)
        self.buyer_contracts = self.buyer_document.filter_descendants(self.buyer_contracts, contracts_to_filter)

    def locations_vendable(self):
        # Using the locations_vendable check from the sift_controller
        geo_code_check = (
                Q(geo__locations__code=self.postal_code) | Q(offer_contracts__geo__locations__code=self.postal_code)
        )
        geo_sifted = self.buyer_contracts[0].get_queryset().filter(geo_code_check)

        # This removes descendants that don't have the geo and aren't inheriting
        geo_descendants = geo_sifted.get_descendants().filter(inherit_geos=False).exclude(geo_code_check)
        if geo_descendants:
            inherit_off_no_geo_descendants = geo_descendants.get_descendants(include_self=True).exclude(
                geo_code_check).values_list('id', flat=True)
            geo_sifted = geo_sifted.exclude(id__in=inherit_off_no_geo_descendants)
        print('test')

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
        return contracts_to_filter, bg_multi_search.execute()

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

    def capped_month_or_day(self, cap_multi_search, lead_multi_search):
        capped_contracts = []
        responses = cap_multi_search.execute()
        for index, response in enumerate(responses):
            if response.hits:
                month_limit = response.hits[0].limit
                leads_sold = lead_multi_search[index].count()
                if leads_sold >= month_limit:
                    capped_contracts.append(self.buyer_contracts[index])
        return capped_contracts

    def build_caps_multi_search(self):
        month_start = datetime(day=1, month=self.date.month, year=self.date.year)
        month_end = datetime(day=calendar.monthrange(self.date.year, self.date.month)[1], month=self.date.month,
                             year=self.date.year)
        day_start = datetime.combine(self.date, time.min)  # datetime.datetime(2021, 11, 5, 0, 0)
        day_end = datetime.combine(self.date, time.max)

        month_filter = {"gte": month_start, "lte": month_end}
        day_filter = {"gte": day_start, "lte": day_end}

        ml_multi_search = MultiSearch(index='leads')
        dl_multi_search = MultiSearch(index='leads')
        mc_multi_search = MultiSearch(index='month_caps')
        dc_multi_search = MultiSearch(index='day_caps')

        for contract in self.buyer_contracts:
            offer_id_query = contract.get_offers_query()
            ml_multi_search = ml_multi_search.add(
                LeadDocument.search().query(offer_id_query).query("range", sold_at=month_filter))
            dl_multi_search = dl_multi_search.add(
                LeadDocument.search().query(offer_id_query).query("range", sold_at=day_filter))
            mc_multi_search = mc_multi_search.add(
                Search().query('match', parent__id=contract.caps).query("range", date=month_filter))
            dc_multi_search = dc_multi_search.add(
                Search().query('match', parent__id=contract.caps).query("range", date=day_filter))
        return ml_multi_search, dl_multi_search, mc_multi_search, dc_multi_search
