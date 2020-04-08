from django.contrib import admin

from buyers.models import BuyerContract, Offer, BuyerGroup
from forms.models import Form
from mptt.admin import DraggableMPTTAdmin


admin.site.register(BuyerContract, DraggableMPTTAdmin,
                    list_display=('tree_actions', 'indented_title',
                                  'client', 'name', 'form', 'caps', 'offers',
                                  'created_at', 'updated_at'),
                    list_display_links=('indented_title', 'client', 'form'),
                    )

admin.site.register(Offer, admin.ModelAdmin,
                    list_display=('name', 'contract', 'product'))


admin.site.register(Form, admin.ModelAdmin,
                    list_display=('pk', 'buyer_contract')
                    )

admin.site.register(BuyerGroup, admin.ModelAdmin)
