from django.contrib import admin
from forms import models as forms_models

admin.site.register(forms_models.BaseField, admin.ModelAdmin)
admin.site.register(forms_models.BaseTextField, admin.ModelAdmin)
admin.site.register(forms_models.BaseOptionField, admin.ModelAdmin)
admin.site.register(forms_models.BaseOption, admin.ModelAdmin)
admin.site.register(forms_models.BaseBooleanField, admin.ModelAdmin)
admin.site.register(forms_models.Field, admin.ModelAdmin)
admin.site.register(forms_models.TextField, admin.ModelAdmin)
admin.site.register(forms_models.OptionField, admin.ModelAdmin)
admin.site.register(forms_models.Option, admin.ModelAdmin)
admin.site.register(forms_models.BooleanField, admin.ModelAdmin)
admin.site.register(forms_models.InjectedField, admin.ModelAdmin)
admin.site.register(forms_models.AdditionalFormContentTcpa, admin.ModelAdmin)
