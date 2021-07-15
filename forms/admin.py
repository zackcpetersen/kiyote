from django.contrib import admin
from forms import models as forms_models

admin.site.register(forms_models.BaseHiddenField, admin.ModelAdmin)
admin.site.register(forms_models.BaseField, admin.ModelAdmin)
admin.site.register(forms_models.BaseTextField, admin.ModelAdmin)
admin.site.register(forms_models.BaseOptionField, admin.ModelAdmin)
admin.site.register(forms_models.BaseOption, admin.ModelAdmin)
admin.site.register(forms_models.BaseBooleanField, admin.ModelAdmin)
admin.site.register(forms_models.HiddenField, admin.ModelAdmin)
admin.site.register(forms_models.TextField, admin.ModelAdmin)
admin.site.register(forms_models.OptionField, admin.ModelAdmin)
admin.site.register(forms_models.Option, admin.ModelAdmin)
admin.site.register(forms_models.BooleanField, admin.ModelAdmin)
admin.site.register(forms_models.CreatedAtInjectedField, admin.ModelAdmin)
admin.site.register(forms_models.AdditionalFormContent, admin.ModelAdmin)
admin.site.register(forms_models.AdditionalFormContentDoubleOptIn, admin.ModelAdmin)
