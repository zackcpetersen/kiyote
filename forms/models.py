from decimal import Decimal

from django import forms as django_forms
from django.core.validators import RegexValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

from forms import constants as forms_constants
from forms import exceptions as form_exceptions
from neutron.mixins import DeletionProtectionMixin, TimestampMixin


@receiver(pre_save, sender='forms.OptionField')
def check_option_field_total_weight(instance, **kwargs):
    option_fields_excluding_self = instance.form.get_inherited_fields.filter(
        optionfield__isnull=False).exclude(pk=instance.pk)
    total_weight = sum(option_fields_excluding_self.values_list('optionfield__weight', flat=True))
    instance.weight = Decimal(instance.weight) or 0
    if (total_weight + instance.weight) > 1 and instance.weight > 0:
        raise form_exceptions.OptionFieldWeightException(total_weight)


def check_option_score(option, options_excluding_self):
    total_score = sum(options_excluding_self.values_list('score', flat=True))
    option.score = option.score or 0
    if (total_score + option.score) > 100 and option.score > 0:
        raise form_exceptions.OptionScoreException(total_score)


def change_name_if_name_mutable(sender, instance, **kwargs):
    if instance.pk:
        object = sender.objects.get(pk=instance.pk)
        if not object.name == instance.name:
            if object.name_mutable:
                object.name = instance.name
            else:
                raise form_exceptions.NameCannotBeChangedException(instance.pk)


def change_default_if_true(sender, instance, **kwargs):
    if instance.default:
        # Updates all other additional_form_content_double_opt_in instances to have a default of False
        AdditionalFormContentDoubleOptIn.objects.exclude(id=instance.id).update(default=False)


@receiver(pre_save, sender='forms.Option')
def check_options_total_score(instance, **kwargs):
    options_excluding_self = instance.field.options.exclude(pk=instance.pk)
    check_option_score(instance, options_excluding_self)


@receiver(pre_save, sender='forms.BaseOption')
def check_base_option_total_score(instance, **kwargs):
    base_options_excluding_self = instance.field.base_options.exclude(pk=instance.pk)
    check_option_score(instance, base_options_excluding_self)


def check_multi_select_radio(option_field):
    if option_field.type == forms_constants.FIELD_TYPE_RADIO and option_field.multi_select:
        raise form_exceptions.MultiSelectRadioException()


@receiver(pre_save, sender='forms.OptionField')
def check_option_field_choice_type(instance, **kwargs):
    check_multi_select_radio(instance)


@receiver(pre_save, sender='forms.BaseOptionField')
def check_base_option_field_choice_type(instance, **kwargs):
    check_multi_select_radio(instance)


@receiver(pre_save, sender='forms.BaseTextField')
def change_text_field_name(sender, instance, **kwargs):
    change_name_if_name_mutable(sender, instance, **kwargs)


@receiver(pre_save, sender='forms.BaseHiddenField')
def change_hidden_field_name(sender, instance, **kwargs):
    change_name_if_name_mutable(sender, instance, **kwargs)


@receiver(pre_save, sender='forms.BaseBooleanField')
def change_boolean_field_name(sender, instance, **kwargs):
    change_name_if_name_mutable(sender, instance, **kwargs)


@receiver(pre_save, sender='forms.BaseOptionField')
def change_option_field_name(sender, instance, **kwargs):
    change_name_if_name_mutable(sender, instance, **kwargs)


@receiver(post_save, sender='forms.AdditionalFormContentDoubleOptIn')
def change_default_field(sender, instance, **kwargs):
    change_default_if_true(sender, instance, **kwargs)


pre_save.connect(check_option_field_total_weight, sender='forms.OptionField')
pre_save.connect(check_options_total_score, sender='forms.Option')
pre_save.connect(check_base_option_total_score, sender='forms.BaseOption')
pre_save.connect(check_option_field_choice_type, sender='forms.OptionField')
pre_save.connect(check_base_option_field_choice_type, sender='forms.BaseOptionField')
pre_save.connect(change_text_field_name, sender='forms.BaseTextField')
pre_save.connect(change_text_field_name, sender='forms.BaseHiddenField')
pre_save.connect(change_text_field_name, sender='forms.BaseBooleanField')
pre_save.connect(change_text_field_name, sender='forms.BaseOptionField')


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
    name_mutable = models.BooleanField(default=True)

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
        max_length=255, choices=forms_constants.TEXT_FIELD_TYPE_CHOICES)

    def generate(self):
        return django_forms.CharField(label=self.label,
                                      help_text=self.description,
                                      required=self.required)

    def __str__(self):
        return 'BaseTextField: {}'.format(self.name)


class BaseOptionField(BaseField):
    type = models.CharField(
        choices=forms_constants.OPTION_FIELD_TYPE_CHOICES, max_length=255)
    weight = models.DecimalField(decimal_places=2,
                                 max_digits=3,
                                 default=0.00,
                                 validators=[MinValueValidator(0), MaxValueValidator(1)],
                                 help_text='Used to set the weighted value of '
                                           'a field against others in a contract. '
                                           'Should be a two point decimal (i.e. .20)')
    multi_select = models.BooleanField(default=False)

    def get_choices(self):
        return ((base_option['value'], base_option['label']) for base_option in
                self.base_options.values('value', 'label'))

    def generate(self):
        if self.multi_select:
            return django_forms.MultipleChoiceField(choices=self.get_choices(),
                                                    label=self.label,
                                                    help_text=self.description,
                                                    required=self.required)
        return django_forms.ChoiceField(
            choices=self.get_choices(),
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
    score = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Score must total 100 between all options.\n'
                  'We recommend to create all options and then '
                  'set each score')

    def __str__(self):
        return 'BaseOption: {} for {}'.format(self.value, self.field)


class BaseBooleanField(BaseField):
    type = models.CharField(
        max_length=255, choices=forms_constants.BOOLEAN_FIELD_TYPE_CHOICES)

    def generate(self):
        return django_forms.BooleanField(label=self.label,
                                         help_text=self.description,
                                         required=self.required)

    def __str__(self):
        return 'BaseBooleanField: {}'.format(self.name)


class BaseHiddenField(BaseField):
    type = models.CharField(
        max_length=255, choices=forms_constants.HIDDEN_FIELD_TYPE_CHOICES)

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

    @property
    def get_inherited_fields(self):
        if self.get_contract_type:
            return self.get_contract_type.inherited_fields
        return self.fields.all()

    @property
    def get_inherited_additional_form_content(self):
        if self.get_contract_type:
            return self.get_contract_type.inherited_additional_form_content
        return self.additional_form_content

    @property
    def get_inherited_injected_fields(self):
        if self.get_contract_type:
            return self.get_contract_type.inherited_injected_fields
        return self.injected_fields.all()

    def generate_injected_fields(self, lead):
        mapped_data = {}
        for field in self.get_inherited_injected_fields:
            processed_value = field.get_injected_field_type.process(lead)
            mapped_data.update({field.key: processed_value})
        return mapped_data

    def generate(self, data=None):
        django_form = django_forms.Form(data=data)
        for field in self.get_inherited_fields:
            generated_field = field.generate()
            django_form.fields[field.mapping] = generated_field
        return django_form

    def generate_search_form(self, data=None):
        django_form = django_forms.Form(data=data)
        for field in self.fields.all():
            generated_field = field.generate_search_field()
            django_form.fields[field.mapping] = generated_field
        return django_form

    def generate_scrub_form(self, data=None):
        django_form = django_forms.Form(data=data)
        for field in self.get_inherited_fields:
            generated_field = field.generate_scrub_field()
            django_form.fields[field.mapping] = generated_field
        return django_form

    def generate_hidden_fields(self):
        django_form = django_forms.Form()
        for field in self.get_inherited_fields.filter(type='hidden'):
            generated_field = field.generate_delivery_field(field.get_type_field.value)
            django_form.fields[field.mapping] = generated_field
        return django_form

    def generate_delivery_data(self, data=None):
        django_form = django_forms.Form()
        for field in self.get_inherited_fields:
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
    weight = models.DecimalField(decimal_places=2,
                                 max_digits=3,
                                 default=0.00,
                                 validators=[MinValueValidator(0), MaxValueValidator(1)],
                                 help_text='Used to set the weighted value of '
                                           'a field against others in a contract. '
                                           'Should be a two point decimal (i.e. .20)')
    multi_select = models.BooleanField(default=False)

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

    @staticmethod
    def get_choices(options):
        return ((option['mapping'], option['label']) for option in options.values('mapping', 'label'))

    def generate(self, options=None, required=True):
        options = options if options else self.options.all()
        if self.multi_select:
            return django_forms.MultipleChoiceField(
                choices=self.get_choices(options),
                label=self.label,
                help_text=self.base_field.description,
                required=required)
        return django_forms.ChoiceField(
            choices=self.get_choices(options),
            label=self.label,
            help_text=self.base_field.description,
            required=required)

    def generate_scrub_field(self):
        return self.generate(options=self.options.filter(scrub=False).select_related('base_option'),
                             required=self.required)

    def generate_search_field(self):
        return self.generate(options=self.options.filter(scrub=False).select_related('base_option'), required=False)

    def generate_delivery_field(self, value):
        try:
            value_mapping = self.options.get(mapping=value)
        except models.ObjectDoesNotExist:
            raise form_exceptions.FieldDoesNotExistException(value)
        return django_forms.CharField(initial=value_mapping.mapping,
                                      required=self.required)

    @classmethod
    def clone_base_field(cls, form, order, base_field, weight):
        if not isinstance(base_field, BaseOptionField):
            raise ValueError('base_field parameter must be an instance of '
                             'BaseOptionField')

        field = cls.objects.create(base_field=base_field, form=form,
                                   label=base_field.label,
                                   mapping=base_field.name,
                                   type=base_field.type, order=order,
                                   weight=weight,
                                   multi_select=base_field.multi_select)

        base_options = BaseOption.objects.filter(field=base_field)

        for base_option in base_options:
            option = Option.clone_base_option(field, base_option.order, base_option, base_option.score)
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
    score = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text='Score must total 100 between all options.\n'
                  'We recommend to create all options and then '
                  'set each score')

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
    def clone_base_option(cls, field, order, base_option, score):
        if not isinstance(base_option, BaseOption):
            raise ValueError('base_option parameter must be an instance of '
                             'BaseOption')

        option = cls.objects.create(field=field,
                                    base_option=base_option,
                                    order=order,
                                    score=score,
                                    label=base_option.label,
                                    mapping=base_option.value)

        return option


class BooleanField(Field):
    base_field = models.ForeignKey('forms.BaseBooleanField',
                                   on_delete=models.PROTECT)
    additional_form_content = models.ForeignKey('forms.AdditionalFormContentDoubleOptIn',
                                                on_delete=models.SET_NULL,
                                                blank=True, null=True)

    def __str__(self):
        return 'BooleanField: {} Mapping: {} for {}'.format(
            self.label, self.mapping, self.form.pk)

    @classmethod
    def clone_base_field(cls, form, order, base_field):
        return cls.objects.create(base_field=base_field, form=form,
                                  label=base_field.label, mapping=base_field.name,
                                  type=base_field.type, order=order, required=base_field.required)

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


class AdditionalFormContentBase(models.Model):
    """
    AdditionalFormContent and AdditionalFormContentDoubleOptIn are separated so that field
    ordering can be maintained with its additional content (i.e. you want a checkbox with
    additional form content to be towards the top of a form or on a specific page of a multistep)

    AdditionalFormContent can be appended to any form to show content at the end.

    Double opt-in content will always be linked to the double opt-in boolean field -
    otherwise it's possible to separate the boolean field and the content to be accepted
    """
    embed_hidden_field = models.BooleanField(
        default=False, help_text='For use with LeadId and other validation fields')
    additional_content_block = models.CharField(max_length=10000)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.embed_hidden_field and not self.hidden_field:
            raise form_exceptions.AdditionalContentFieldRequiredException()
        super(AdditionalFormContentBase, self).save(*args, **kwargs)

    def __str__(self):
        return '{}'.format(self.additional_content_block[:50])


class AdditionalFormContent(AdditionalFormContentBase):
    hidden_field = models.ForeignKey(
        HiddenField, on_delete=models.CASCADE,
        related_name='additional_form_content',
        blank=True, null=True)
    form = models.ForeignKey(Form, on_delete=models.CASCADE,
                             related_name='additional_form_content')


class AdditionalFormContentDoubleOptIn(AdditionalFormContentBase):
    hidden_field = models.ForeignKey(
        HiddenField, on_delete=models.CASCADE,
        related_name='additional_form_content_double_opt_in',
        blank=True, null=True)
    default = models.BooleanField(default=False)
