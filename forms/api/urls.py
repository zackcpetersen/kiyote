from django.urls import path
from rest_framework import routers

from forms.api import viewsets as form_views

router = routers.DefaultRouter()

router.register(r'forms', form_views.FormViewSet)
router.register(r'base-text-fields', form_views.BaseTextFieldFormSet)
router.register(r'base-boolean-fields', form_views.BaseBooleanFieldFormSet)
router.register(r'base-option-fields', form_views.BaseOptionFieldFormSet)
router.register(r'base-options', form_views.BaseOptionFormSet)
router.register(r'text-fields', form_views.TextFieldFormSet)
router.register(r'boolean-fields', form_views.BooleanFieldFormSet)
router.register(r'option-fields', form_views.OptionFieldFormSet)
router.register(r'options', form_views.OptionFormSet)
router.register(r'injected-field-types', form_views.InjectedFieldTypeFormSet)
router.register(r'injected-fields', form_views.InjectedFieldFormSet)
router.register(r'additional-form-content', form_views.AdditionalFormContentFormSet)

urlpatterns = [
    path('delete-fields/buyers/', form_views.DeleteBuyerContractFormFields.as_view()),
    path('create-text-fields/buyers/', form_views.CreateBuyerContractFormTextFields.as_view()),
    path('create-option-fields/buyers/', form_views.CreateBuyerContractFormOptionFields.as_view()),
    path('used-base-fields/', form_views.UsedBaseFieldView.as_view())
]
