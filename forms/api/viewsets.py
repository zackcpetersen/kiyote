from rest_framework import viewsets
from rest_framework.response import Response

from forms.models import Form, BaseTextField, BaseOptionField, BaseOption, TextField, OptionField, Option
from forms.api.serializers import FormSerializer, BaseOptionFieldSerializer, \
    BaseTextFieldSerializer, BaseOptionSerializer, OptionFieldSerializer, TextFieldSerializer, OptionPostSerializer, OptionGetSerializer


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


class OptionFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Options to be viewed.
    """
    queryset = Option.objects.all()

    def get_serializer_class(self):
        if self.action == 'create':
            return OptionPostSerializer
        return OptionGetSerializer


class OptionFieldFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows OptionFields to be viewed.
    """
    queryset = OptionField.objects.all()
    serializer_class = OptionFieldSerializer


class TextFieldFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows TextFields to be viewed.
    """
    queryset = TextField.objects.all()
    serializer_class = TextFieldSerializer
