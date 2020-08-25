from django.forms import Form, ModelChoiceField

from products.models.core_models import Brand
from products.models.education_models import Campus


class BrandImageForm(Form):
    brand = ModelChoiceField(queryset=Brand.objects.all())


class CampusImageForm(Form):
    campus = ModelChoiceField(queryset=Campus.objects.all())
