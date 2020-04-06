from django.forms import Form, CharField, FileField, FileInput, \
    ModelChoiceField, Textarea, BooleanField

from geos.models import Geo


class GeoAddLocationForm(Form):
    geo = ModelChoiceField(queryset=Geo.objects.all(), to_field_name='pk')
    locations = CharField(max_length=None, widget=Textarea(), required=False)
    csv_file = FileField(max_length=None, widget=FileInput(), required=False)
    nuke_replace = BooleanField(required=False)


class GeoRemoveLocationForm(Form):
    geo = ModelChoiceField(queryset=Geo.objects.all(), to_field_name='pk')
    locations = CharField(max_length=None, widget=Textarea(), required=False)
