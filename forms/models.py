from django import forms as django_forms
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q

from forms import constants
from forms import exceptions as form_exceptions
from neutron.mixins import DeletionProtectionMixin, TimestampMixin


class BaseField(TimestampMixin, DeletionProtectionMixin, models.Model):
    name = models.CharField(
        verbose_name='Form Field Name',
        max_length=255, unique=True,
        validators=[RegexValidator(
            regex=r'^\w+$',
            message='No spaces or special symbols allowed, '
                    'use underscores to separate words')])
    label = models.CharField(verbose_name='Form Field Label', max_length=255)
    description = models.CharField(verbose_name='Form Field Description',
                                   max_length=510, null=True, blank=True)
    required = models.BooleanField(default=False)
    override_id = models.CharField(max_length=255, blank=True, null=True)

    @property
    def get_base_type_field(self):
        if hasattr(self, 'basetextfield'):
            return self.basetextfield
        elif hasattr(self, 'baseoptionfield'):
            return self.baseoptionfield
        elif hasattr(self, 'basebooleanfield'):
            return self.basebooleanfield
        elif hasattr(self, 'basehiddenfield'):
            return self.basehiddenfield
        else:
            return None

    def __str__(self):
        return 'BaseField: {}'.format(self.name)

    def save(self, *args, **kwargs):
        if not self.override_id:
            self.override_id = 'id_{}'.format(self.name)
        super(BaseField, self).save(*args, **kwargs)


class BaseTextField(BaseField):
    type = models.CharField(
        max_length=255, choices=constants.TEXT_FIELD_TYPE_CHOICES)

    def generate(self):
        return django_forms.CharField(label=self.label,
                                      help_text=self.description,
                                      required=self.required)

    def __str__(self):
        return 'BaseTextField: {}'.format(self.name)


class BaseOptionField(BaseField):
    type = models.CharField(
        choices=constants.OPTION_FIELD_TYPE_CHOICES, max_length=255)

    def generate(self):
        return django_forms.ChoiceField(
            choices=[(base_option.value, base_option.label)
                     for base_option in self.base_options.all()],
            label=self.label,
            help_text=self.description, required=self.required)

    def __str__(self):
        return 'BaseOptionField: {}'.format(self.name)


class BaseOption(DeletionProtectionMixin, models.Model):
    field = models.ForeignKey(BaseOptionField, on_delete=models.CASCADE,
                              related_name='base_options')
    label = models.CharField(max_length=255, default='')
    value = models.CharField(max_length=255, default='')
    order = models.PositiveIntegerField(default=999)

    def __str__(self):
        return 'BaseOption: {} for {}'.format(self.value, self.field)


class BaseBooleanField(BaseField):
    type = models.CharField(
        max_length=255, choices=constants.BOOLEAN_FIELD_TYPE_CHOICES)

    def generate(self):
        return django_forms.BooleanField(label=self.label,
                                         help_text=self.description,
                                         required=self.required)

    def __str__(self):
        return 'BaseBooleanField: {}'.format(self.name)


class BaseHiddenField(BaseField):
    type = models.CharField(
        max_length=255, choices=constants.HIDDEN_FIELD_TYPE_CHOICES)

    def generate(self):
        return django_forms.CharField(max_length=1020, required=self.required)

    def __str__(self):
        return 'BaseHiddenField: {}'.format(self.name)


class Form(models.Model):
    def __str__(self):
        return 'Form: {} ({})'.format(self.pk, self.fields.count())

    def __bool__(self):
        return self.fields.exists()

    @property
    def get_contract_type(self):
        if hasattr(self, 'buyercontract'):
            return self.buyercontract
        elif hasattr(self, 'partnercontract'):
            return self.partnercontract
        elif hasattr(self, 'offercontract'):
            return self.offercontract
        elif hasattr(self, 'apiintegrationcontract'):
            return self.apiintegrationcontract
        else:
            return None

    @property
    def buyer_contract(self):
        if hasattr(self, 'buyercontract'):
            return self.buyercontract.pk

    @property
    def offer_contract(self):
        if hasattr(self, 'offercontract'):
            return self.offercontract.pk

    @property
    def apiintegration_contract(self):
        if hasattr(self, 'apiintegrationcontract'):
            return self.apiintegrationcontract.pk

    def get_inherited_fields(self):
        if self.get_contract_type:
            return self.get_contract_type.inherited_fields
        return self.fields.all()

    def get_inherited_injected_fields(self):
        if self.get_contract_type:
            return self.get_contract_type.inherited_injected_fields
        return self.injected_fields.all()

    def generate_injected_fields(self, lead):
        mapped_data = {}
        # can we do the same here?
        # injected_fields = self.injected_fields.filter()
        for field in self.get_inherited_injected_fields():
            processed_value = field.get_injected_field_type.process(lead)
            mapped_data.update({field.key: processed_value})
        return mapped_data

    def generate(self, data=None):
        django_form = django_forms.Form(data=data)
        for field in self.get_inherited_fields():
            generated_field = field.generate()
            django_form.fields[field.get_type_field.base_field.name] = generated_field
        return django_form

    def generate_search_form(self, data=None):
        django_form = django_forms.Form(data=data)
        for field in self.get_inherited_fields():
            generated_field = field.generate_search_field()
            django_form.fields[field.get_type_field.base_field.name] = generated_field
        return django_form

    def generate_scrub_form(self, data=None):
        django_form = django_forms.Form(data=data)
        for field in self.get_inherited_fields():
            generated_field = field.generate_scrub_field()
            django_form.fields[field.get_type_field.base_field.name] = generated_field
        return django_form

    def generate_hidden_fields(self):
        django_form = django_forms.Form()
        for field in self.get_inherited_fields().filter(type='hidden').prefetch_related('get_type_field__value'):
            generated_field = field.generate_delivery_field(field.get_type_field.value)
            django_form.fields[field.mapping] = generated_field
        return django_form

    def generate_delivery_data(self, data=None):
        django_form = django_forms.Form()
        for field in self.get_inherited_fields():
            field_name = data.get(field.mapping)
            if field_name:
                generated_field = field.generate_delivery_field(field_name)
                django_form.fields[field.mapping] = generated_field
        return django_form


class Field(DeletionProtectionMixin, models.Model):
    form = models.ForeignKey(Form, on_delete=models.CASCADE,
                             related_name='fields')
    label = models.CharField(max_length=1020, null=True, blank=True)
    mapping = models.CharField(max_length=2048)
    order = models.PositiveSmallIntegerField(default=0)
    deliver = models.BooleanField(default=True)
    type = models.CharField(max_length=1020, null=True, blank=True)
    required = models.BooleanField(default=False)

    def __str__(self):
        return 'Field: {} Mapping: {} for {}'.format(self.label, self.mapping,
                                                     self.form.pk)

    @property
    def get_type_field(self):
        if hasattr(self, 'textfield'):
            return self.textfield
        elif hasattr(self, 'optionfield'):
            return self.optionfield
        elif hasattr(self, 'booleanfield'):
            return self.booleanfield
        elif hasattr(self, 'hiddenfield'):
            return self.hiddenfield
        return None

    @property
    def base_field_type(self):
        if hasattr(self, 'base_field'):
            return self.base_field.type

    @property
    def base_field_name(self):
        if hasattr(self, 'base_field'):
            return self.base_field.name

    @property
    def contract(self):
        if hasattr(self.form, 'buyercontract'):
            return self.form.buyercontract.pk
        elif hasattr(self.form, 'offercontract'):
            return self.form.offercontract.pk
        elif hasattr(self.form, 'apiintegrationcontract'):
            return self.form.apiintegrationcontract.pk
        return None

    def generate(self):
        return self.get_type_field.generate()

    def generate_scrub_field(self):
        return self.get_type_field.generate_scrub_field()

    def generate_search_field(self):
        return self.get_type_field.generate_search_field()

    def generate_delivery_field(self, value):
        return self.get_type_field.generate_delivery_field(value=value)


class TextField(Field):
    base_field = models.ForeignKey('forms.BaseTextField',
                                   on_delete=models.PROTECT)

    def __str__(self):
        return 'TextField: {} Mapping: {} for {}'.format(self.label,
                                                         self.mapping,
                                                         self.form.pk)

    @classmethod
    def clone_base_field(cls, form, order, base_field):
        if not isinstance(base_field, BaseTextField):
            raise ValueError('base_field parameter must be an instance of '
                             'BaseTextField')

        return cls.objects.create(base_field=base_field, form=form,
                                  label=base_field.label, mapping=base_field.name,
                                  type=base_field.type, order=order)

    def generate(self, initial=None, required=False):
        return django_forms.CharField(label=self.label,
                                      help_text=self.base_field.description,
                                      required=required, initial=initial)

    def generate_scrub_field(self):
        return self.generate(required=self.required)

    def generate_search_field(self):
        return self.generate(required=False)

    def generate_delivery_field(self, value):
        return self.generate(initial=value, required=self.required)


class OptionField(Field):
    base_field = models.ForeignKey('forms.BaseOptionField',
                                   on_delete=models.PROTECT)

    def __str__(self):
        return 'OptionField: {} - {} Mapping: {} for {}'.format(self.pk,
                                                                self.label,
                                                                self.mapping,
                                                                self.form.pk)

    @property
    def inactive_options(self):
        active_options = self.options.values_list('base_option__pk', flat=True)
        inactive_options = []
        for base_option in self.base_field.base_options.exclude(
                pk__in=active_options):
            inactive_options.append({
                'base_field': base_option.field.pk,
                'label': base_option.label,
                'value': base_option.value,
                'order': base_option.order,
                'base_option': base_option.id
            })
        return inactive_options

    def generate(self, options=None, required=True):
        options = options if options else self.options.all()
        return django_forms.ChoiceField(
            choices=[(option.base_option.value, option.label)
                     for option in options],
            label=self.label,
            help_text=self.base_field.description,
            required=required)

    def generate_scrub_field(self):
        return self.generate(options=self.options.filter(scrub=False), required=self.required)

    def generate_search_field(self):
        return self.generate(options=self.options.filter(scrub=False), required=False)

    def generate_delivery_field(self, value):
        try:
            value_mapping = self.options.get(mapping=value)
        except models.ObjectDoesNotExist:
            raise form_exceptions.FieldDoesNotExistException(value)
        return django_forms.CharField(initial=value_mapping.mapping,
                                      required=self.required)

    @classmethod
    def clone_base_field(cls, form, order, base_field):
        if not isinstance(base_field, BaseOptionField):
            raise ValueError('base_field parameter must be an instance of '
                             'BaseOptionField')

        field = cls.objects.create(base_field=base_field, form=form,
                                   label=base_field.label, mapping=base_field.name,
                                   type=base_field.type, order=order)

        base_options = BaseOption.objects.filter(field=base_field)

        for base_option in base_options:
            option = Option.clone_base_option(field, base_option.order,
                                              base_option)
            field.options.add(option)

        return field


class Option(models.Model):
    field = models.ForeignKey(OptionField, on_delete=models.CASCADE,
                              related_name='options')

    base_option = models.ForeignKey('forms.BaseOption',
                                    on_delete=models.PROTECT)

    order = models.PositiveSmallIntegerField(default=0)
    label = models.CharField(max_length=255, null=True, blank=True)
    mapping = models.CharField(max_length=255, null=True, blank=True)
    scrub = models.BooleanField(default=False)
    hide = models.BooleanField(default=False)

    class Meta:
        ordering = ['order']

    @property
    def base_option_value(self):
        return self.base_option.value

    def __str__(self):
        return 'Option: {} Mapping: {} for {} for '.format(self.label,
                                                           self.mapping,
                                                           self.field)

    @classmethod
    def clone_base_option(cls, field, order, base_option):
        if not isinstance(base_option, BaseOption):
            raise ValueError('base_option parameter must be an instance of '
                             'BaseOption')

        option = cls.objects.create(field=field,
                                    base_option=base_option,
                                    order=order,
                                    label=base_option.label,
                                    mapping=base_option.value)

        return option


class BooleanField(Field):
    base_field = models.ForeignKey('forms.BaseBooleanField',
                                   on_delete=models.PROTECT)

    def __str__(self):
        return 'BooleanField: {} Mapping: {} for {}'.format(
            self.label, self.mapping, self.form.pk)

    @classmethod
    def clone_base_field(cls, form, order, base_field):
        return cls.objects.create(base_field=base_field, form=form,
                                  label=base_field.label, mapping=base_field.name,
                                  type=base_field.type, order=order)
    # everything is in here already, debug

    def generate(self, initial=None, required=True):
        return django_forms.BooleanField(label=self.label,
                                         help_text=self.base_field.description,
                                         required=required, initial=initial)

    def generate_scrub_field(self):
        return self.generate(required=self.required)

    def generate_search_field(self):
        return self.generate(required=False)

    def generate_delivery_field(self, value):
        return self.generate(initial=value, required=self.required)


class HiddenField(Field):
    base_field = models.ForeignKey(BaseHiddenField, on_delete=models.PROTECT, blank=True, null=True)
    value = models.CharField(max_length=2048, blank=True, null=True)

    @classmethod
    def clone_base_field(cls, form, order, base_field):
        return cls.objects.create(base_field=base_field, form=form,
                                  label=base_field.label, mapping=base_field.name,
                                  order=order, type=base_field.type)

    def generate(self, initial=None, required=True):
        return django_forms.CharField(
            max_length=1020, required=required,
            initial=self.value if self.value else initial)

    def generate_scrub_field(self):
        return self.generate(required=self.required)

    def generate_search_field(self):
        return self.generate(required=False)

    def generate_delivery_field(self, value=None):
        return self.generate(initial=value, required=self.required)

    def __str__(self):
        return 'HiddenField: {} Mapping: {} for {}'.format(
            self.label, self.mapping, self.form.pk)


class InjectedField(models.Model):
    # Intentionally separate from other field types
    form = models.ForeignKey(Form, related_name='injected_fields',
                             on_delete=models.CASCADE)
    key = models.CharField(max_length=255)

    def __str__(self):
        return '{} - {}'.format(self.__class__.__name__, self.key)

    @property
    def get_injected_field_type(self):
        if hasattr(self, 'createdatinjectedfield'):
            return self.createdatinjectedfield
        elif hasattr(self, 'leaddatainjectedfield'):
            return self.leaddatainjectedfield
        return None

    def process(self, lead):
        raise NotImplementedError


class CreatedAtInjectedField(InjectedField):
    format = models.CharField(max_length=255,
                              help_text='Example: %Y-%m-%d',
                              default='%Y-%m-%d')

    def process(self, lead):
        return lead.created_at.strftime(self.format)


class LeadDataInjectedField(InjectedField):
    lead_attribute = models.CharField(max_length=255,
                                      help_text='Examples: email, ip_address, postal_code, etc.. If the attribute'
                                                ' does not exist in lead_data, \'None\' will be returned')

    def process(self, lead):
        return lead.lead_data.get(self.lead_attribute)


class AdditionalFormContent(models.Model):
    # TODO make sure these show in api responses and FPI
    """
    This and AdditionalFormContentDoubleOptIn are separated so that field
    ordering can be maintained with its additional content

    This model can be appended to any form to show content at the end.

    Double opt-in content will always be linked to the double opt-in boolean field -
    otherwise it's possible to separate the boolean field and the content to be accepted
    """
    form = models.ForeignKey(Form, on_delete=models.CASCADE,
                             related_name='additional_form_content')
    embed_hidden_field = models.BooleanField(default=False,
                                             help_text='For use with LeadId and other validation fields')
    hidden_field = models.ForeignKey(HiddenField,
                                     on_delete=models.CASCADE,
                                     blank=True, null=True)
    additional_content_block = models.CharField(max_length=10000)

    def save(self, *args, **kwargs):
        if self.embed_hidden_field and not self.hidden_field:
            raise form_exceptions.AdditionalContentFieldRequiredException()
        super(AdditionalFormContent, self).save(*args, **kwargs)


class AdditionalFormContentDoubleOptIn(models.Model):
    embed_hidden_field = models.BooleanField(default=False,
                                             help_text='For use with LeadId and other validation fields')
    hidden_field = models.ForeignKey(HiddenField,
                                     on_delete=models.CASCADE,
                                     related_name='additional_form_content',
                                     blank=True, null=True)
    additional_content_block = models.CharField(max_length=10000)
    boolean_field = models.ForeignKey(BooleanField, on_delete=models.CASCADE,
                                      related_name='additional_form_content')

    def save(self, *args, **kwargs):
        if self.embed_hidden_field and not self.hidden_field:
            raise form_exceptions.AdditionalContentFieldRequiredException()
        super(AdditionalFormContentDoubleOptIn, self).save(*args, **kwargs)
