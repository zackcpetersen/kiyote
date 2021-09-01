from django.contrib import admin

from buyers.models import BuyerContract, OfferContract, Offer, BuyerGroup, Portal
from forms.models import Form
from mptt.admin import DraggableMPTTAdmin, MPTTModelAdmin

admin.site.register(BuyerContract, DraggableMPTTAdmin,
                    list_display=('tree_actions', 'indented_title',
                                  'client', 'name', 'form', 'caps',
                                  'created_at', 'updated_at'),
                    list_display_links=('indented_title', 'client', 'form'))

admin.site.register(OfferContract, MPTTModelAdmin,
                    list_display=('name', 'parent', 'client', 'form',
                                  'created_at', 'updated_at'),
                    list_display_links=('name', 'client', 'form'))

admin.site.register(Offer, admin.ModelAdmin,
                    list_display=('name', 'contract', 'product'))

admin.site.register(Form, admin.ModelAdmin,
                    list_display=('pk', 'buyercontract', 'offercontract'))

admin.site.register(BuyerGroup, admin.ModelAdmin)

admin.site.register(Portal, admin.ModelAdmin)
