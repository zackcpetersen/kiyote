from rest_framework import viewsets

from forms.models import Form, BaseTextField, BaseOptionField, BaseOption
from forms.api.serializers import FormSerializer, BaseOptionFieldSerializer, \
    BaseTextFieldSerializer, BaseOptionSerializer


class FormViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Forms to be viewed.
    """
    queryset = Form.objects.all()
    serializer_class = FormSerializer


class BaseTextFieldFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BaseTextFields to be viewed.
    """
    queryset = BaseTextField.objects.all()
    serializer_class = BaseTextFieldSerializer


class BaseOptionFieldFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BaseOptionFields to be viewed.
    """
    queryset = BaseOptionField.objects.all()
    serializer_class = BaseOptionFieldSerializer


class BaseOptionFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BaseOptions to be viewed.
    """
    queryset = BaseOption.objects.all()
    serializer_class = BaseOptionSerializer
