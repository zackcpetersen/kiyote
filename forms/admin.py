from django.contrib import admin
from forms.models import BaseField, BaseTextField, BaseOptionField, BaseOption
from forms.models import Form, Field, TextField, OptionField, Option


class FormAdmin(admin.ModelAdmin):
    pass


class BaseFormAdmin(admin.ModelAdmin):
    pass


admin.site.register(BaseField, BaseFormAdmin)
admin.site.register(BaseTextField, BaseFormAdmin)
admin.site.register(BaseOptionField, BaseFormAdmin)
admin.site.register(BaseOption, BaseFormAdmin)

admin.site.register(Form, FormAdmin)
admin.site.register(Field, FormAdmin)
admin.site.register(TextField, FormAdmin)
admin.site.register(OptionField, FormAdmin)
admin.site.register(Option, FormAdmin)