from rest_framework import views, viewsets
from rest_framework.response import Response

from forms import forms as form_forms
from forms.api.serializers import BaseOptionFieldSerializer, \
    BaseTextFieldSerializer, BaseOptionSerializer, BuyerContractFormSerializer,\
    FormSerializer, OptionFieldSerializer, TextFieldSerializer, \
    OptionPostSerializer, OptionGetSerializer
from forms.models import Form, BaseTextField, BaseOptionField, BaseOption, \
    TextField, OptionField, Option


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


class CreateFormFields(views.APIView):
    @staticmethod
    def create_fields(form, field_model):
        contracts = form.cleaned_data['contracts']
        for contract in contracts:
            field_model.objects.create(
                base_field=form.cleaned_data['base_field'],
                form=contract.form,
                label=form.cleaned_data['label'],
                mapping=form.cleaned_data['mapping'],
                order=form.cleaned_data['order'],
                deliver=form.cleaned_data['deliver'],
                type=form.cleaned_data['type'])


class CreateBuyerContractFormTextFields(CreateFormFields):
    def post(self, request):
        form = form_forms.BuyerContractCreateTextFieldForm(request.data)

        if form.is_valid():
            self.create_fields(form, TextField)
            serializer = BuyerContractFormSerializer(form.cleaned_data['contracts'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CreateBuyerContractFormOptionFields(CreateFormFields):
    def post(self, request):
        form = form_forms.BuyerContractCreateOptionFieldForm(request.data)

        if form.is_valid():
            self.create_fields(form, OptionField)
            serializer = BuyerContractFormSerializer(form.cleaned_data['contracts'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class DeleteBuyerContractFormFields(views.APIView):
    def post(self, request):
        form = form_forms.BuyerContractDeleteFieldsForm(request.data)

        if form.is_valid():
            contract = form.cleaned_data['contract']
            field_pks = form.cleaned_data['fields'].values('pk')
            contract.form.fields.filter(pk__in=field_pks).delete()
            serializer = BuyerContractFormSerializer(contract)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)
