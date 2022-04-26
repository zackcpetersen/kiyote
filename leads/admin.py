from django.contrib import admin

from leads.models import Lead, DuplicateTransaction, FormTransaction, \
    CapTransaction, SuppressionTransaction, DeliveryTransaction, Reason, RegexPiece, ReasonMapping, LeadComment


class LeadsAdmin(admin.ModelAdmin):
    pass


admin.site.register(Lead, LeadsAdmin)
admin.site.register(DuplicateTransaction, LeadsAdmin)
admin.site.register(FormTransaction, LeadsAdmin)
admin.site.register(CapTransaction, LeadsAdmin)
admin.site.register(SuppressionTransaction, LeadsAdmin)
admin.site.register(DeliveryTransaction, LeadsAdmin)
admin.site.register(Reason, LeadsAdmin)
admin.site.register(RegexPiece, LeadsAdmin)
admin.site.register(ReasonMapping, LeadsAdmin)
admin.site.register(LeadComment, LeadsAdmin)
