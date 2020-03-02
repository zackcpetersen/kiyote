from django.contrib import admin
from forms.models import BaseField, BaseTextField, BaseOptionField, BaseOption
from forms.models import Form, Field, TextField, OptionField, Option


class FormAdmin(admin.ModelAdmin):
    pass



admin.site.register(BaseField, FormAdmin)
admin.site.register(BaseTextField, FormAdmin)
admin.site.register(BaseOptionField, FormAdmin)
admin.site.register(BaseOption, FormAdmin)

admin.site.register(Form, FormAdmin)
admin.site.register(Field, FormAdmin)
admin.site.register(TextField, FormAdmin)
admin.site.register(OptionField, FormAdmin)
admin.site.register(Option, FormAdmin)