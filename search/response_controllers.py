class SearchResultController:
    """
    Use these integration_controllers as a template to standardize API offers to look the same as our own
    Link them together to make this structure:

    SearchResultController.offers = SearchOfferController
    SearchOfferController.product_groups = SearchProductGroupController
    SearchOfferController.custom_questions = SearchCustomQuestionController
    SearchCustomQuestionController.options = SearchCustomQuestionOptionController
    SearchProductGroupController.products = SearchEducationProductController

    You will likely want to start at the bottom (SearchEducationProductController) and build towards the top
    """
    def __init__(self, search_id=None, offers=None):
        self.id = search_id
        self.offers = offers if offers else []
        self.offer_hashes = {}


class SearchOfferController:
    def __init__(self, offer_id=None, name=None, short_description=None,
                 logos=None, website=None):
        self.id = offer_id
        self.name = name
        self.short_description = short_description
        self.logos = logos
        self.website = website
        self.product_groups = []
        self.custom_questions = []


class SearchProductGroupController:
    def __init__(self, id=None, name=None, short_description=None, logos=None,
                 is_online=False, address1=None, address2=None, city=None, state=None,
                 postal_code=None, phone_type=None, phone_number=None, phone_extension=None,
                 description=None):
        self.id = id
        self.name = name
        self.short_description = short_description
        self.logos = logos
        self.is_online = is_online
        self.address1 = address1
        self.address2 = address2
        self.city = city
        self.state = state
        self.postal_code = postal_code
        self.phone_type = phone_type
        self.phone_number = phone_number
        self.phone_extension = phone_extension
        self.description = description
        self.products = []


class SearchCustomQuestionController:
    def __init__(self, field_id=None, field_type=None, mapping=None,
                 label=None, order=None, required=None, value=None):
        self.id = field_id
        self.type = field_type
        self.mapping = mapping
        self.label = label
        self.order = order
        self.required = required
        self.value = value
        self.options = []


class SearchCustomQuestionOptionController:
    def __init__(self, option_id=None, order=None, label=None, value=None):
        self.id = option_id
        self.order = order
        self.label = label
        self.value = value


class SearchEducationProductController:
    def __init__(self, product_id=None, name=None, short_description=None,
                 area_of_interest=None, degree_level=None, description=None,
                 offer_hash=None):
        self.vertical = 'education'
        self.id = product_id
        self.name = name
        self.short_description = short_description
        self.area_of_interest = area_of_interest
        self.degree_level = degree_level
        self.description = description
        self.offer_hash = offer_hash
