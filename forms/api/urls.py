from django.urls import path
from rest_framework import routers

from forms.api import viewsets as form_views

router = routers.DefaultRouter()

router.register(r'forms', form_views.FormViewSet)
router.register(r'base-hidden-fields', form_views.BaseHiddenFieldViewSet)
router.register(r'base-text-fields', form_views.BaseTextFieldViewSet)
router.register(r'base-boolean-fields', form_views.BaseBooleanFieldViewSet)
router.register(r'base-option-fields', form_views.BaseOptionFieldViewSet)
router.register(r'base-options', form_views.BaseOptionViewSet)
router.register(r'hidden-fields', form_views.HiddenFieldViewSet)
router.register(r'text-fields', form_views.TextFieldViewSet)
router.register(r'boolean-fields', form_views.BooleanFieldViewSet)
router.register(r'option-fields', form_views.OptionFieldViewSet)
router.register(r'options', form_views.OptionViewSet)
router.register(r'additional-form-content', form_views.AdditionalFormContentViewSet)
router.register(r'additional-form-content-double-opt-in', form_views.AdditionalFormContentDoubleOptInViewSet)
router.register(r'injected-fields/created-at', form_views.CreatedAtInjectedFieldViewSet)
router.register(r'injected-fields/lead-data', form_views.LeadDataInjectedFieldViewSet)

urlpatterns = [
    path('delete-fields/buyers/', form_views.DeleteBuyerContractFormFields.as_view()),
    path('create-text-fields/buyers/', form_views.CreateBuyerContractFormTextFields.as_view()),
    path('create-option-fields/buyers/', form_views.CreateBuyerContractFormOptionFields.as_view()),
    path('used-base-fields/', form_views.UsedBaseFieldView.as_view()),
    path('bulk-option-create/', form_views.BulkCreateOptionsView.as_view()),
    path('form-fields-bulk-update/', form_views.FormFieldsBulkUpdateView.as_view()),
    path('option-bulk-update/', form_views.OptionBulkUpdateView.as_view()),
    path('base-option-bulk-update/', form_views.BaseOptionBulkUpdateView.as_view())
]
