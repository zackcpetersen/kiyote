from rest_framework import views, viewsets
from rest_framework.response import Response

from forms import forms as form_forms
from forms.api import serializers as form_serializers
from forms.models import Form, BaseTextField, BaseOptionField, BaseOption, \
    TextField, OptionField, Option, InjectedField, InjectedFieldType, \
    AdditionalFormContentTcpa


class FormViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Forms to be viewed.
    """
    queryset = Form.objects.all()
    serializer_class = form_serializers.FormSerializer


class BaseTextFieldFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BaseTextFields to be viewed.
    """
    queryset = BaseTextField.objects.all()
    serializer_class = form_serializers.BaseTextFieldSerializer


class BaseOptionFieldFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BaseOptionFields to be viewed.
    """
    queryset = BaseOptionField.objects.all()
    serializer_class = form_serializers.BaseOptionFieldSerializer


class BaseOptionFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BaseOptions to be viewed.
    """
    queryset = BaseOption.objects.all()
    serializer_class = form_serializers.BaseOptionSerializer


class OptionFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Options to be viewed.
    """
    queryset = Option.objects.all()

    def get_serializer_class(self):
        if self.action == 'create':
            return form_serializers.OptionPostSerializer
        return form_serializers.OptionGetSerializer


class OptionFieldFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows OptionFields to be viewed.
    """
    queryset = OptionField.objects.all()
    serializer_class = form_serializers.OptionFieldSerializer


class TextFieldFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows TextFields to be viewed.
    """
    queryset = TextField.objects.all()
    serializer_class = form_serializers.TextFieldSerializer


class InjectedFieldTypeFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows InjectedFieldTypes to be viewed.
    """
    queryset = InjectedFieldType.objects.all()
    serializer_class = form_serializers.InjectedFieldTypeSerializer


class InjectedFieldFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows InjectedFields to be viewed.
    """
    queryset = InjectedField.objects.all()
    serializer_class = form_serializers.InjectedFieldSerializer


class CreateFormFields(views.APIView):
    @staticmethod
    def create_fields(form, field_model):
        contract_forms = form.cleaned_data['contract_forms']
        for contract_form in contract_forms:
            field_model.objects.create(
                base_field=form.cleaned_data['base_field'],
                form=contract_form,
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
            serializer = form_serializers.FormSerializer(
                form.cleaned_data['contract_forms'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CreateBuyerContractFormOptionFields(CreateFormFields):
    def post(self, request):
        form = form_forms.BuyerContractCreateOptionFieldForm(request.data)

        if form.is_valid():
            self.create_fields(form, OptionField)
            serializer = form_serializers.FormSerializer(
                form.cleaned_data['contract_forms'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class DeleteBuyerContractFormFields(views.APIView):
    def post(self, request):
        form = form_forms.BuyerContractDeleteFieldsForm(request.data)

        if form.is_valid():
            contract_form = form.cleaned_data['form']
            field_pks = form.cleaned_data['fields'].values('pk')
            contract_form.fields.filter(pk__in=field_pks).delete()
            serializer = form_serializers.FormSerializer(contract_form)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CreateFormInjectedFieldTypes(views.APIView):
    @staticmethod
    def create_injected_field_types(form, field_model):
        field_type = form.cleaned_data['type']
        field_model.objects.create(field_type=field_type)


class CreateBuyerContractFormInjectedFieldTypes(CreateFormInjectedFieldTypes):
    def post(self, request):
        form = form_forms.BuyerContractCreateInjectedFieldTypeForm(
            request.data)
        if form.is_valid():
            self.create_injected_field_types(form, InjectedFieldType)


class CreateFormInjectedFields(views.APIView):
    @staticmethod
    def create_injected_fields(form, field_model):
        contract_forms = form.cleaned_data['contract_forms']
        for contract_form in contract_forms:
            field_model.objects.create(
                form=contract_form,
                field_type=form.cleaned_data['field_type'],
                field_key=form.cleaned_data['field_key'],
                field_value=form.cleaned_data['field_value'],
                posting_params=form.cleaned_data['posting_params'])


class CreateBuyerContractFormInjectedFields(CreateFormInjectedFields):
    def post(self, request):
        form = form_forms.BuyerContractCreateInjectedFieldForm(request.data)

        if form.is_valid():
            self.create_injected_fields(form, InjectedField)
            serializer = form_serializers.FormSerializer(
                form.cleaned_data['contract_forms'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class DeleteBuyerContractFormInjectedFields(views.APIView):
    def post(self, request):
        form = form_forms.BuyerContractDeleteInjectedFieldsForm(request.data)

        if form.is_valid():
            contract_form = form.cleaned_data['form']
            injected_field_pks = form.cleaned_data['injected_fields'].values('pk')
            contract_form.fields.filter(pk__in=injected_field_pks).delete()
            serializer = form_serializers.FormSerializer(contract_form)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class AdditionalFormContentFormSet(viewsets.ModelViewSet):
    """
    API endpoint that allows InjectedFields to be viewed.
    """
    queryset = AdditionalFormContentTcpa.objects.all()
    serializer_class = form_serializers.AdditionalFormContentTcpaSerializer


class CreateFormAdditionalFormContent(views.APIView):
    @staticmethod
    def create_additional_form_content(form, additional_content_model):
        contract_forms = form.cleaned_data['contract_forms']
        for contract_form in contract_forms:
            additional_content_model.objects.create(
                form=contract_form,
                additional_content_type=form.cleaned_data['additional_content_type'],
                additional_content_block=form.cleaned_data['additional_content_block'],
                leadid_toggle=form.cleaned_data['leadid_toggle'],
                double_optin=form.cleaned_data['double_optin'])


class CreateBuyerContractFormAdditionalFormContent(CreateFormAdditionalFormContent):
    def post(self, request):
        form = form_forms.ContractAdditionalFormContentTcpaForm(request.data)

        if form.is_valid():
            self.create_additional_form_content(form,
                                                AdditionalFormContentTcpa)
            serializer = form_serializers.AdditionalFormContentTcpaSerializer(
                form.cleaned_data['contract_forms'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)
