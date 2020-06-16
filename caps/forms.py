from django.forms import Form, DateField, IntegerField


class CapsForm(Form):
    date = DateField(required=False)
    months = IntegerField(required=False, min_value=1)
