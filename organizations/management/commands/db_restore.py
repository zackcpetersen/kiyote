import datetime
import pytz
from random import choices, choice, seed, randint
import string

from django.core.management.base import BaseCommand
from django_tenants.utils import get_tenant_model, tenant_context

from accounts.models import User
from billing.models import XeroClientCredentials
from buyers.models import BuyerContract, OfferContract
from clients.models import Client
from contracts import constants as contract_constants
from contracts.models import Vertical
from deliveries.models import IntegrationDelivery, BaseDelivery
from deliveries.types import HttpPostDelivery, RawJsonHttpPostDelivery
from integrations.controllers.leadhoop import constants as leadhoop_constants
from integrations.controllers.leadhoop.example_search_response import astoria_search_response
from integrations import models as integration_models
from integrations.response_parsers.leadcurrent_response_parser import LeadCurrentResponseParser
from integrations.response_parsers.leadhoop_response_parser import LeadHoopResponseParser
from leads.api.serializers import LeadDataSerializer
from leads.forms import LeadSubmitForm
from leads.models import Lead
from partners.models import Campaign, Channel, PartnerContract
from products.constants import education_constants
from products.constants import employment_constants
from products.models import core_models
from products.models import education_models
from products.models import employment_models
from search.models import ParentSearch


class Command(BaseCommand):
    help = 'Restore Database for local environment'

    def __init__(self, *args, **kwargs):
        super(Command, self).__init__(*args, **kwargs)
        self.bulk_leads_list = []
        self.start_date = datetime.datetime.now(
            tz=pytz.UTC) - datetime.timedelta(days=30)
        self.end_date = datetime.datetime.now(tz=pytz.UTC)
        seed(1)

    def handle(self, *args, **kwargs):
        tenant = get_tenant_model().objects.get(schema_name='kiyote')
        with tenant_context(tenant):
            if not Client.objects.exists():
                User.objects.create_superuser(email='admin@neutroninteractive.com',
                                              first_name='admin', last_name='kiyote',
                                              password='sw33tc4ndy')
                self.create_verticals()
                self.create_partner()
                self.create_buyer()
                self.create_api_integrations()
                self.create_billing()
                self.create_searches()
                self.lead_creation()

                self.stdout.write(self.style.SUCCESS(
                    'Successfully repopulated database for local environment'))
            else:
                self.stdout.write(self.style.ERROR('Clients already exist, cannot restore db'))

    def create_verticals(self):
        self.education_vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.employment_vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EMPLOYMENT)

        self.brand_main = core_models.Brand.objects.create(name='UEI College')
        self.brand_secondary = core_models.Brand.objects.create(
            name='Florida Career College')
        self.brand_employment = core_models.Brand.objects.create(name='Amazon')

        self.campus_main = education_models.Campus.objects.create(
            name='Bakersfield', phone_number='4804206969',
            brand=self.brand_main)
        self.campus_secondary = education_models.Campus.objects.create(
            name='Boynton Beach', phone_number='4804206969',
            brand=self.brand_secondary)
        self.education_product_main = education_models.EducationProduct.objects.create(
            name='Medical Assistant', product_group=self.campus_main,
            area_of_interest=education_constants.AREAS_OF_INTEREST[8][0],
            degree_level=education_constants.DEGREE_LEVEL[1][0])
        self.education_product_secondary = education_models.EducationProduct.objects.create(
            name='Automotive Technician', product_group=self.campus_main,
            area_of_interest=education_constants.AREAS_OF_INTEREST[12][0],
            degree_level=education_constants.DEGREE_LEVEL[0][0])
        self.education_product_automotive_repair = education_models.EducationProduct.objects.create(
            name='Automotive Repair', product_group=self.campus_main,
            area_of_interest=education_constants.AREAS_OF_INTEREST[12][0],
            degree_level=education_constants.DEGREE_LEVEL[0][0])
        self.education_product_motorcycle_repair = education_models.EducationProduct.objects.create(
            name='Motorcycle Repair', product_group=self.campus_main,
            area_of_interest=education_constants.AREAS_OF_INTEREST[12][0],
            degree_level=education_constants.DEGREE_LEVEL[0][0])
        self.education_product_motorcycle_engineer = education_models.EducationProduct.objects.create(
            name='Motorcycle Engineer', product_group=self.campus_main,
            area_of_interest=education_constants.AREAS_OF_INTEREST[12][0],
            degree_level=education_constants.DEGREE_LEVEL[0][0])
        self.education_product_masters_medical = education_models.EducationProduct.objects.create(
            name='Masters in Medical Assitanting', product_group=self.campus_main,
            area_of_interest=education_constants.AREAS_OF_INTEREST[9][0],
            degree_level=education_constants.DEGREE_LEVEL[4][0])
        self.education_product_doctorate_medical = education_models.EducationProduct.objects.create(
            name='Doctorate in Medical Assistanting', product_group=self.campus_main,
            area_of_interest=education_constants.AREAS_OF_INTEREST[9][0],
            degree_level=education_constants.DEGREE_LEVEL[5][0])

        self.employment_location = employment_models.EmploymentLocation.objects.create(
            name='Greater Salt Lake', brand=self.brand_employment)
        self.employment_product = employment_models.EmploymentProduct.objects.create(
            name='Warehouse Worker', product_group=self.employment_location,
            work_type=employment_constants.WORK_TYPE_OTHER)

    def create_partner(self):
        self.partner_client = Client.objects.create(name='Education Dynamics',
                                                    slug='education_dynamics')
        self.api_channel = Channel.objects.create(name='API Contracts')
        self.main_channel = Channel.objects.create(name='Best Buyers')
        self.partner_contract = PartnerContract.objects.create(
            client=self.partner_client,
            name='Education Dynamics',
            status=contract_constants.STATUS_ACTIVE, channel=self.main_channel,
            billing_id='abc123')
        self.partner_contract_child1 = PartnerContract.objects.create(
            client=self.partner_client,
            name='Education Dynamics Web',
            status=contract_constants.STATUS_ACTIVE,
            parent=self.partner_contract,
            billing_id='abc123')
        self.partner_contract_child2 = PartnerContract.objects.create(
            client=self.partner_client,
            name='Education Dynamics Call',
            status=contract_constants.STATUS_ACTIVE,
            parent=self.partner_contract,
            billing_id='abc123')
        self.partner_contract_descendant1 = PartnerContract.objects.create(
            client=self.partner_client,
            name='Education Dynamics Web Capped',
            status=contract_constants.STATUS_ACTIVE,
            parent=self.partner_contract_child1,
            billing_id='abc123')
        self.partner_contract_descendant2 = PartnerContract.objects.create(
            client=self.partner_client,
            name='Education Dynamics Web Uncapped',
            status=contract_constants.STATUS_ACTIVE,
            parent=self.partner_contract_child1,
            billing_id='abc123')
        self.partner_contract_deep_descendant1 = PartnerContract.objects.create(
            client=self.partner_client,
            name='Education Dynamics Web Capped Nested',
            status=contract_constants.STATUS_ACTIVE,
            parent=self.partner_contract_descendant1,
            billing_id='abc123')
        self.partner_contract_2 = PartnerContract.objects.create(
            client=self.partner_client,
            name='Api Contract',
            status=contract_constants.STATUS_ACTIVE,
            channel=self.api_channel,
            billing_id='abc123')
        self.partner_contract_organic = PartnerContract.objects.create(
            client=self.partner_client,
            name='Organic Partner Contract',
            status=contract_constants.STATUS_ACTIVE,
            billing_id='abc123')
        self.organic_campaign = Campaign.objects.create(
            contract=self.partner_contract_organic, name='organic'
        )
        # Override organic campaign code from default to 'organic'
        self.organic_campaign.code = 'organic'
        self.organic_campaign.save()
        self.api_campaign = Campaign.objects.create(
            contract=self.partner_contract_2, name='api campaign')
        self.campaign_contract = Campaign.objects.create(
            contract=self.partner_contract,
            name='Web - Primary')
        self.campaign_child1 = Campaign.objects.create(
            contract=self.partner_contract_child1,
            name='Web - Secondary')
        self.campaign_child2 = Campaign.objects.create(
            contract=self.partner_contract_child2,
            name='Call')
        self.campaign_descendant1 = Campaign.objects.create(
            contract=self.partner_contract_descendant1,
            name='Web - Capped')
        self.campaign_descendant2 = Campaign.objects.create(
            contract=self.partner_contract_descendant2,
            name='Web - Uncapped')
        self.campaign_deep_descendant1 = Campaign.objects.create(
            contract=self.partner_contract_deep_descendant1,
            name='Web - Capped Nested 1')
        self.campaign_deep_descendant1b = Campaign.objects.create(
            contract=self.partner_contract_deep_descendant1,
            name='Web - Capped Nested 2')

    def create_buyer(self):
        self.buyer_client = Client.objects.create(name='IEC', slug='iec')
        self.buyer_contract = BuyerContract.objects.create(
            client=self.buyer_client,
            name='UEI',
            rpl=10,
            status=contract_constants.STATUS_ACTIVE,
            vertical=self.education_vertical,
            billing_id='abc123')
        self.buyer_contract.channels.add(self.main_channel)
        self.employment_buyer_contract = BuyerContract.objects.create(
            client=self.buyer_client,
            name='Amazon',
            status=contract_constants.STATUS_ACTIVE,
            vertical=self.employment_vertical)
        self.employment_buyer_contract.channels.add(self.main_channel)
        self.buyer_contract_child1 = BuyerContract.objects.create(
            client=self.buyer_client,
            name='Capped',
            rpl=10,
            status=contract_constants.STATUS_ACTIVE,
            parent=self.buyer_contract,
            vertical=self.education_vertical,
            billing_id='abc123')
        self.buyer_contract_child2 = BuyerContract.objects.create(
            client=self.buyer_client,
            name='Uncapped',
            rpl=10,
            status=contract_constants.STATUS_ACTIVE,
            parent=self.buyer_contract,
            vertical=self.education_vertical,
            billing_id='abc123')
        self.buyer_contract_descendant1 = BuyerContract.objects.create(
            client=self.buyer_client,
            name='Bakersfield',
            rpl=10,
            status=contract_constants.STATUS_ACTIVE,
            parent=self.buyer_contract_child2,
            vertical=self.education_vertical,
            billing_id='abc123')
        self.buyer_contract_descendant2 = BuyerContract.objects.create(
            client=self.buyer_client,
            name='Washington',
            rpl=10,
            status=contract_constants.STATUS_ACTIVE,
            parent=self.buyer_contract_child2,
            vertical=self.education_vertical,
            billing_id='abc123')
        self.buyer_contract_deep_descendant1 = BuyerContract.objects.create(
            client=self.buyer_client,
            name='Bakersfield Military',
            rpl=10,
            status=contract_constants.STATUS_ACTIVE,
            parent=self.buyer_contract_child2,
            vertical=self.education_vertical,
            billing_id='abc123')
        self.offer_contract_employment = OfferContract.objects.create(
            client=self.buyer_client, name='Amazon Warehouse Worker',
            status=contract_constants.STATUS_ACTIVE, offer_data={'product_id': self.employment_product.pk},
            parent=self.employment_buyer_contract)
        self.brand_main = core_models.Brand.objects.create(name='UEI College')
        self.campus_main = education_models.Campus.objects.create(
            name='Bakersfield', phone_number='4804206969',
            brand=self.brand_main)
        self.brand_secondary = core_models.Brand.objects.create(
            name='Florida Career College')
        self.campus_secondary = education_models.Campus.objects.create(
            name='Boynton Beach', phone_number='4804206969',
            brand=self.brand_secondary)
        self.product_main = education_models.EducationProduct.objects.create(
            name='Medical Assistant', product_group=self.campus_main,
            area_of_interest=education_constants.AREAS_OF_INTEREST[8][0],
            degree_level=education_constants.DEGREE_LEVEL[1][0])
        self.product_secondary = education_models.EducationProduct.objects.create(
            name='Automotive Technician', product_group=self.campus_main,
            area_of_interest=education_constants.AREAS_OF_INTEREST[12][0],
            degree_level=education_constants.DEGREE_LEVEL[0][0])
        self.offer_contract_main = OfferContract.objects.create(
            client=self.buyer_client, name='Medical Assistant',
            status=contract_constants.STATUS_ACTIVE, offer_data={'product_id': self.education_product_main.pk},
            parent=self.buyer_contract)
        self.offer_contract_child1a = OfferContract.objects.create(
            client=self.buyer_client, name='Automotive Technician',
            status=contract_constants.STATUS_ACTIVE, offer_data={
                'product_id': self.education_product_secondary.pk},
            parent=self.buyer_contract_child1)
        self.offer_contract_child1b = OfferContract.objects.create(
            client=self.buyer_client, name='Automotive Repair',
            status=contract_constants.STATUS_ACTIVE, offer_data={
                'product_id': self.education_product_automotive_repair.pk},
            parent=self.buyer_contract_child1)
        self.offer_contract_descendant1a = OfferContract.objects.create(
            client=self.buyer_client, name='Motorcycle Repair',
            status=contract_constants.STATUS_ACTIVE, offer_data={
                'product_id': self.education_product_motorcycle_repair.pk},
            parent=self.buyer_contract_descendant1)
        self.offer_contract_descendant1b = OfferContract.objects.create(
            client=self.buyer_client, name='Motorcycle Engineer',
            status=contract_constants.STATUS_ACTIVE, offer_data={
                'product_id': self.education_product_motorcycle_engineer.pk},
            parent=self.buyer_contract_descendant1)
        self.offer_contract_descendant2 = OfferContract.objects.create(
            client=self.buyer_client, name='Masters in Medical Assistanting', status=contract_constants.STATUS_ACTIVE,
            offer_data={'product_id': self.education_product_masters_medical.pk},
            parent=self.buyer_contract_descendant2)
        self.offer_contract_deep_descendant1 = OfferContract.objects.create(
            client=self.buyer_client, name='Doctorate in Medical Assistanting', status=contract_constants.STATUS_ACTIVE,
            offer_data={'product_id': self.education_product_doctorate_medical.pk},
            parent=self.buyer_contract_deep_descendant1)

    def create_api_integrations(self):
        self.api_client = Client.objects.create(name='API Contracts', slug='api-contracts')

        self.integration_contract_provide = integration_models.ApiIntegrationContract.objects.create(
            status=contract_constants.STATUS_ACTIVE,
            client=self.api_client,
            name='Provide Media',
            order=2,
            vertical=self.education_vertical)
        self.integration_contract_astoria = integration_models.ApiIntegrationContract.objects.create(
            status=contract_constants.STATUS_ACTIVE,
            client=self.api_client,
            name='AstoriaWeb',
            order=1,
            vertical=self.education_vertical)
        self.integration_contract_degreescout = integration_models.ApiIntegrationContract.objects.create(
            status=contract_constants.STATUS_ACTIVE,
            client=self.api_client,
            name='DegreeScoutWeb',
            order=3,
            vertical=self.education_vertical)

        self.integration_contract_provide.channels.add(self.api_channel)
        self.integration_contract_astoria.channels.add(self.api_channel)
        self.integration_contract_degreescout.channels.add(self.api_channel)

        self.api_integration_provide = integration_models.LeadHoopApiIntegration.objects.create(
            name='ProvideMediaWeb',
            contract=self.integration_contract_provide,
            search_url='http://providemedia-api.leadhoop.com/v1/searches',
            submit_url='http://providemedia-api.leadhoop.com/v1/lead_requests',
            api_partner_code='s0O5wBs6hmiRyf7cqp1Eqw',
            api_username='RyanK1',
            api_password='WebNeu#@!',
            version=leadhoop_constants.LEADHOOP_API_V1)
        self.api_integration_astoria = integration_models.LeadHoopApiIntegration.objects.create(
            name='AstoriaWeb',
            contract=self.integration_contract_astoria,
            search_url='http://astoria-api.leadhoop.com/v1/searches',
            submit_url='http://astoria-api.leadhoop.com/v1/lead_requests',
            api_partner_code='Kvq1piITHvLRokf7VaJbYw',
            api_username='Ninteractive',
            api_password='E6B139dfyXye')
        self.api_integration_degreescout = integration_models.LeadCurrentApiIntegration.objects.create(
            name='DegreeScoutWeb',
            contract=self.integration_contract_degreescout,
            search_url='https://leadcurrentcrm.com/onesearch/xapiv3/search/',
            submit_url='https://leadcurrentcrm.com/onesearch/xapiv3/submit/',
            access_key='6e296fe9-635f-48d0-a480-42eae54984d3')

        self.provide_base_delivery = BaseDelivery.objects.create(target='https://provide.com',
                                                                 type=HttpPostDelivery.label())
        self.astoria_base_delivery = BaseDelivery.objects.create(target='https://astoria.com',
                                                                 type=HttpPostDelivery.label())
        self.degree_scout_base_delivery = BaseDelivery.objects.create(target='https://degreescout.com',
                                                                      type=RawJsonHttpPostDelivery.label())

        self.provide_delivery = IntegrationDelivery.objects.create(
            base_delivery=self.provide_base_delivery,
            integration_contract=self.integration_contract_provide,
            response_parser=LeadHoopResponseParser)
        self.astoria_delivery = IntegrationDelivery.objects.create(
            base_delivery=self.astoria_base_delivery,
            integration_contract=self.integration_contract_astoria,
            response_parser=LeadHoopResponseParser)
        self.degree_scout_delivery = IntegrationDelivery.objects.create(
            base_delivery=self.degree_scout_base_delivery,
            integration_contract=self.integration_contract_degreescout,
            response_parser=LeadCurrentResponseParser)

    def create_billing(self):
        self.billing_integration = XeroClientCredentials.objects.create(
            integration_name='XeroIntegration - from script',
            client_id='B5A3E0172BA7467BB588F973D8BC32FF',
            client_secret='VQPg1R5z4zUeWCQbVBMRDrjGZtcrCarNxsDYiUv3gItQ-tPf')

    def create_searches(self):
        parent_search_data = {'email': 'myfakeemail@gmail.com', 'campaign': self.api_campaign.code,
                              'vertical': self.education_vertical.name,
                              'leadidtoken': '5CEB86DD-954A-96AC-FC57-47813E9DC426', 'ip_address': '173.165.135.98',
                              'postal_code': '84102', 'city': 'salt lake city', 'state': 'ut', 'first_name': 'zack',
                              'last_name': 'petersen', 'phone': '4894046968', 'address': '123 tall st.',
                              'education_level': 'associates', 'is_registered_nurse': False, 'is_cna': False,
                              'hs_grad_year': '2014', 'high_school_gpa': None, 'birthdate': '09/08/1995', 'gender': 'M',
                              'military_status': False, 'learning_location_preference': 'both', 'citizenship': False,
                              'start_date': 'less_than_1_month', 'how_likely_to_enroll': 'very_likely',
                              'xxTrustedFormToken': '', 'xxTrustedFormCertUrl': '',
                              'optin_leadid': '5B0C4D5A-BA87-92F7-ED10-BD3E01972188', 'area_of_interest': '9',
                              'degree_level': 'associates', 'signup_url': 'http://degreeconnector.com/co.html',
                              'referrer_url': 'collegeoverview.com'}
        self.parent_search = ParentSearch.objects.create(
            vertical=self.education_vertical,
            campaign=self.api_campaign,
            search_params=parent_search_data)

        converted_params = {'lead[email]': 'jakslddasdd@gmail.com', 'subid': 'AC-DV0BWXX0NS',
                            'lead[ip]': '173.165.135.98', 'lead_address[zip]': '84102',
                            'lead_address[city]': 'salt lake city', 'lead_address[state]': 'ut',
                            'lead[firstname]': 'zack', 'lead[lastname]': 'petersen', 'lead[phone1]': '4894046968',
                            'lead_address[address]': '123 tall st.', 'lead_education[education_level_id]': '7',
                            'lead_background[rn_license]': 87, 'lead_education[grad_year]': '2014',
                            'lead[dob]': '1995-09-08', 'lead[age]': 26, 'lead[gender]': 'M',
                            'lead_background[military_type]': None, 'lead_education[school_type]': '3',
                            'lead_background[us_citizen]': None, 'lead_education[start_date]': '48',
                            'lead_education[level_interest]': '47', 'lead[service_trusted_form]': '',
                            'lead[service_leadid]': '5B0C4D5A-BA87-92F7-ED10-BD3E01972188',
                            'lead_education[area_of_studies][]': '6',
                            'lead[signup_url]': 'http://degreeconnector.com/co.html', 'test': True,
                            'partner_code': 'Kvq1piITHvLRokf7VaJbYw'}
        parsed_request_body = {'lead[email]': ['jakslddasdd@gmail.com'], 'subid': ['AC-DV0BWXX0NS'],
                               'lead[ip]': ['173.165.135.98'], 'lead_address[zip]': ['84102'],
                               'lead_address[city]': ['salt lake city'], 'lead_address[state]': ['ut'],
                               'lead[firstname]': ['zack'], 'lead[lastname]': ['petersen'],
                               'lead[phone1]': ['4894046968'], 'lead_address[address]': ['123 tall st.'],
                               'lead_education[education_level_id]': ['7'], 'lead_background[rn_license]': ['87'],
                               'lead_education[grad_year]': ['2014'], 'lead[dob]': ['1995-09-08'], 'lead[age]': ['26'],
                               'lead[gender]': ['M'], 'lead_education[school_type]': ['3'],
                               'lead_education[start_date]': ['48'], 'lead_education[level_interest]': ['47'],
                               'lead[service_leadid]': ['5B0C4D5A-BA87-92F7-ED10-BD3E01972188'],
                               'lead_education[area_of_studies][]': ['6'],
                               'lead[signup_url]': ['http://degreeconnector.com/co.html'], 'test': ['True'],
                               'partner_code': ['Kvq1piITHvLRokf7VaJbYw']}
        request_headers = {'User-Agent': 'python-requests/2.26.0', 'Accept-Encoding': 'gzip, deflate', 'Accept': '*/*',
                           'Connection': 'keep-alive', 'Authorization': 'Basic TmludGVyYWN0aXZlOkU2QjEzOWRmeVh5ZQ==',
                           'Content-Length': '826', 'Content-Type': 'application/x-www-form-urlencoded'}

        self.leadhoop_integration_search1 = integration_models.LeadHoopIntegrationSearch.objects.create(
            integration=self.api_integration_astoria,
            parent=self.parent_search,
            converted_params=converted_params,
            status_code=200,
            raw_response='{"errors":{"partner_code":["Proactive Timeout"]}}',
            request_body=parsed_request_body,
            request_headers=request_headers,
            parsed_response=astoria_search_response,
            has_results=True,
            successful=True,
            errors=[],
            data={})
        self.leadhoop_integration_search1.standardize_response()

        # doing a bunch of this manually so we have something to work with after a db restore
        first_hash, *remaining = self.leadhoop_integration_search1.offer_hashes
        form = LeadSubmitForm(
            {'search_id': self.parent_search.pk,
             'offer_hash': first_hash})
        form_valid = form.is_valid()
        print('form_valid', form_valid)
        lead_data = LeadDataSerializer({**form.cleaned_data, 'lead_data': form.data}).data
        lead = Lead.objects.create(
            api_contract=self.integration_contract_astoria,
            sold_at=datetime.datetime.now(tz=pytz.UTC),
            campaign=self.api_campaign,
            data=lead_data)
        print('lead pk', lead.pk)

    def lead_creation(self):
        for campaign in [self.campaign_contract,
                         self.campaign_child1,
                         self.campaign_child2,
                         self.campaign_descendant1,
                         self.campaign_descendant2,
                         self.campaign_deep_descendant1,
                         self.campaign_deep_descendant1b]:
            for integration in [self.integration_contract_provide,
                                self.integration_contract_astoria,
                                self.integration_contract_degreescout]:
                self.create_leads(campaign, integration=integration)
            for offer_contract in [self.offer_contract_main,
                                   self.offer_contract_child1a,
                                   self.offer_contract_child1b,
                                   self.offer_contract_descendant1a,
                                   self.offer_contract_descendant1b,
                                   self.offer_contract_descendant2,
                                   self.offer_contract_deep_descendant1]:
                self.create_leads(campaign, offer_contract=offer_contract)
        Lead.objects.bulk_create(self.bulk_leads_list)

    def create_leads(self, campaign, integration=None, offer_contract=None):
        first_names = ['Alexa', 'Kayden', 'Janiyah', 'Alden', 'Amara', 'Julianna', 'Teresa', 'Mark', 'Cason', 'Phoenix',
                       'August', 'Jocelynn', ]
        last_names = ['Conway', 'Brock', 'Olson', 'Esparza', 'Carson', 'Choi', 'Baird', 'Mason', 'Morris', 'Benitez',
                      'Cantu', 'Gonzales', ]
        states = ['AL', 'AK', 'AS', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'DC', 'FM', 'FL', 'GA', 'GU', 'HI', 'ID', 'IL',
                  'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MH', 'MD', 'MA', 'MI', 'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH',
                  'NJ', 'NM', 'NY', 'NC', 'ND', 'MP', 'OH', 'OK', 'OR', 'PW', 'PA', 'PR', 'RI', 'SC', 'SD', 'TN', 'TX',
                  'UT', 'VT', 'VI', 'VA', 'WA', 'WV', 'WI', 'WY', ]
        street_names = ['Cypress Court', '6th Avenue', 'Fawn Court', '5th Avenue', 'Fairview Road', 'Williams Street',
                        'Briarwood Court', 'Main Street West', 'Summit Avenue', 'Jackson Street', 'Fieldstone Drive',
                        'Morris Street', ]
        cities = ['Ely', 'Altus', 'Seward', 'Pocatello', 'Muskogee', 'El Centro', 'Dothan', 'College Park', 'Saugus',
                  'Charles Town', ]
        for day in self.date_range(self.start_date, self.end_date):
            email = ''.join(choices(string.ascii_letters + string.digits, k=10)) + '@gmail.com'
            revenue = randint(20, 50)
            payout = randint(10, 15)
            margin = revenue - payout
            address = str(randint(100, 9999)) + ' ' + choice(street_names)
            self.bulk_leads_list.append(Lead(
                created_at=day,
                revenue=revenue,
                payout=payout,
                margin=margin,
                data={'lead_data': {
                    'email': email,
                    'first_name': choice(first_names),
                    'last_name': choice(last_names),
                    'address': address,
                    'city': choice(cities),
                    'state': choice(states),
                    'postal_code': randint(11111, 99999),
                    'phone': randint(1111111111, 9999999999),
                    'year_birth': randint(1978, 2006),
                    'hs_grad_year': randint(1995, 2021)
                }},
                campaign=campaign,
                api_contract=integration if integration else None,
                offer=offer_contract.offer if offer_contract else None,
                sold_at=day))

    @staticmethod
    def date_range(start, end):
        for n in range(int((end - start).days)):
            yield start + datetime.timedelta(n)
