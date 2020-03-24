from django.urls import path
from leads.api import viewsets as leads_views


urlpatterns = [
    path('submit/', leads_views.SubmissionView.as_view()),
]
