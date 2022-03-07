from rest_framework import views, viewsets
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from forms import forms as form_forms
from forms.api import serializers as form_serializers
from forms import models as form_models
from neutron.utils import csv_parse_to_dict


class FormViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Forms to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = form_models.Form.objects.all().select_related('buyercontract', 'offercontract').prefetch_related(
        'fields', 'injected_fields', 'additional_form_content')
    serializer_class = form_serializers.FormSerializer


class BaseHiddenFieldViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = form_models.BaseHiddenField.objects.all()
    serializer_class = form_serializers.BaseHiddenFieldSerializer


class BaseTextFieldViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BaseTextFields to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = form_models.BaseTextField.objects.all()
    serializer_class = form_serializers.BaseTextFieldSerializer


class BaseBooleanFieldViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BaseBooleanFields to be viewed
    """
    permission_classes = [IsAdmin]

    queryset = form_models.BaseBooleanField.objects.all()
    serializer_class = form_serializers.BaseBooleanFieldSerializer


class BaseOptionFieldViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BaseOptionFields to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = form_models.BaseOptionField.objects.all()
    serializer_class = form_serializers.BaseOptionFieldSerializer


class BaseOptionViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BaseOptions to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = form_models.BaseOption.objects.all()
    serializer_class = form_serializers.BaseOptionSerializer


class OptionViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Options to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = form_models.Option.objects.all()

    def get_serializer_class(self):
        if self.action == 'create':
            return form_serializers.OptionPostSerializer
        return form_serializers.OptionGetSerializer


class OptionFieldViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows OptionFields to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = form_models.OptionField.objects.all()
    serializer_class = form_serializers.OptionFieldSerializer


class TextFieldViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows TextFields to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = form_models.TextField.objects.all()
    serializer_class = form_serializers.TextFieldSerializer


class BooleanFieldViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BooleanFields to be viewed
    """
    permission_classes = [IsAdmin]

    queryset = form_models.BooleanField.objects.all()
    serializer_class = form_serializers.BooleanFieldSerializer


class HiddenFieldViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = form_models.HiddenField.objects.all()
    serializer_class = form_serializers.HiddenFieldSerializer


class CreatedAtInjectedFieldViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows InjectedFields to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = form_models.CreatedAtInjectedField.objects.all()
    serializer_class = form_serializers.CreatedAtInjectedFieldSerializer


class LeadDataInjectedFieldViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = form_models.LeadDataInjectedField.objects.all()
    serializer_class = form_serializers.LeadDataInjectedFieldSerializer


class AdditionalFormContentViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows AdditionalFormContent to be viewed.
    """
    permission_classes = [IsAdmin]

    queryset = form_models.AdditionalFormContent.objects.all()
    serializer_class = form_serializers.AdditionalFormContentSerializer


class AdditionalFormContentDoubleOptInViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = form_models.AdditionalFormContentDoubleOptIn.objects.all()
    serializer_class = form_serializers.AdditionalFormContentDoubleOptInSerializer

    def list(self, request, *args, **kwargs):
        """
        Overriding this view to be able to pass a `default` param
        and return only the default AdditionalFormContentDoubleOptIn
        """
        queryset = self.filter_queryset(self.get_queryset())
        if request.GET.get('default'):
            queryset = queryset.filter(default=True)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class CreateFormFields(views.APIView):
    permission_classes = [IsAdmin]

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
    permission_classes = [IsAdmin]

    def post(self, request):
        form = form_forms.BuyerContractCreateTextFieldForm(request.data)

        if form.is_valid():
            self.create_fields(form, form_models.TextField)
            serializer = form_serializers.FormSerializer(
                form.cleaned_data['contract_forms'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CreateBuyerContractFormBooleanFields(CreateFormFields):
    permission_classes = [IsAdmin]

    def post(self, request):
        form = form_forms.BuyerContractCreateBooleanFieldForm(request.data)

        if form.is_valid():
            self.create_fields(form, form_models.BooleanField)
            serializer = form_serializers.FormSerializer(
                form.cleaned_data['contract_forms'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CreateBuyerContractFormOptionFields(CreateFormFields):
    permission_classes = [IsAdmin]

    def post(self, request):
        form = form_forms.BuyerContractCreateOptionFieldForm(request.data)

        if form.is_valid():
            self.create_fields(form, form_models.OptionField)
            serializer = form_serializers.FormSerializer(
                form.cleaned_data['contract_forms'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class DeleteBuyerContractFormFields(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        form = form_forms.BuyerContractDeleteFieldsForm(request.data)

        if form.is_valid():
            contract_form = form.cleaned_data['form']
            field_pks = form.cleaned_data['fields'].values('pk')
            contract_form.fields.filter(pk__in=field_pks).delete()
            serializer = form_serializers.FormSerializer(contract_form)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class UsedBaseFieldView(views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        form = form_forms.UsedBaseFieldForm(request.GET)
        if form.is_valid():
            serializer = form_serializers.UsedBaseFieldSerializer(
                form.cleaned_data['used_fields'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class BulkCreateOptionsView(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        form = form_forms.BulkOptionCreateForm(data=request.data, files=request.FILES)

        if form.is_valid():
            base_field_pk = {'field': form.cleaned_data['base_field']}
            parsed_csv_list = csv_parse_to_dict(csv_field=form.cleaned_data['csv_file'], extra_fields=base_field_pk,
                                                is_file=True)
            bulk_options = [form_models.BaseOption(**option_dict) for option_dict in parsed_csv_list]
            form_models.BaseOption.objects.bulk_create(bulk_options)
            serializer = form_serializers.BaseOptionSerializer(parsed_csv_list, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class BulkUpdateParentView(views.APIView):
    permission_classes = [IsAdmin]

    def check_serializer(self, serializer):
        if serializer.is_valid():
            data = serializer.validated_data
            return Response(status=200, data=data)
        return Response(status=400, data=serializer.errors)


class FormFieldsBulkUpdateView(BulkUpdateParentView):
    def post(self, request):
        serializer = form_serializers.FormFieldsBulkUpdateCleaningSerializer(data=request.data, many=True)
        return self.check_serializer(serializer)


class OptionBulkUpdateView(BulkUpdateParentView):
    def post(self, request):
        serializer = form_serializers.OptionBulkUpdateSerializer(data=request.data, many=True)
        return self.check_serializer(serializer)


class BaseOptionBulkUpdateView(BulkUpdateParentView):
    def post(self, request):
        serializer = form_serializers.BaseOptionBulkUpdateSerializer(data=request.data, many=True)
        return self.check_serializer(serializer)
