from django.contrib import admin

from buyers.models import BuyerContract, Offer

from mptt.admin import DraggableMPTTAdmin


admin.site.register(BuyerContract, DraggableMPTTAdmin,
                    list_display=('tree_actions', 'indented_title',
                                  'client', 'name', 'organization', 'form', 'caps', 'offers', 'created_at',
                                  'updated_at'),
                    list_display_links=('indented_title', 'client', 'form'),
                    )

admin.site.register(Offer, admin.ModelAdmin)
