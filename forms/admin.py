from django.contrib import admin
from forms import models as forms_models


class FormAdmin(admin.ModelAdmin):
    pass


class BaseFormAdmin(admin.ModelAdmin):
    pass


admin.site.register(forms_models.BaseField, BaseFormAdmin)
admin.site.register(forms_models.BaseTextField, BaseFormAdmin)
admin.site.register(forms_models.BaseOptionField, BaseFormAdmin)
admin.site.register(forms_models.BaseOption, BaseFormAdmin)
admin.site.register(forms_models.BaseBooleanField, BaseFormAdmin)

admin.site.register(forms_models.Field, FormAdmin)
admin.site.register(forms_models.TextField, FormAdmin)
admin.site.register(forms_models.OptionField, FormAdmin)
admin.site.register(forms_models.Option, FormAdmin)
admin.site.register(forms_models.BooleanField, FormAdmin)

admin.site.register(forms_models.InjectedFieldType, FormAdmin)
admin.site.register(forms_models.InjectedField, FormAdmin)
admin.site.register(forms_models.AdditionalFormContentTcpa, FormAdmin)
