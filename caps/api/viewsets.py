from rest_framework import views, viewsets
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from caps.api import serializers
from caps import forms
from caps.models import Caps, DayCap, MonthCap


class CapsViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new caps
    """
    permission_classes = [IsAdmin]

    queryset = Caps.objects.all().prefetch_related('monthcap_set', 'daycap_set')
    serializer_class = serializers.CapsSerializer


class DayCapViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new day caps
    """
    permission_classes = [IsAdmin]

    queryset = DayCap.objects.all()
    serializer_class = serializers.DayCapSerializer


class MonthCapViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new month caps
    """
    permission_classes = [IsAdmin]

    queryset = MonthCap.objects.all()
    serializer_class = serializers.MonthCapSerializer


class DayCapBulkUpdateView(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        form = forms.DayCapBulkCreateForm(request.data)
        if form.is_valid():
            existing_caps = form.cleaned_data['existing_caps']
            existing_caps.update(limit=form.cleaned_data['limit'])

            bulk_caps = [DayCap(parent=form.cleaned_data['parent'],
                                limit=form.cleaned_data['limit'],
                                date=cap_date) for cap_date in form.cleaned_data['new_dates']]
            new_caps = DayCap.objects.bulk_create(bulk_caps)
            new_cap_pks = [cap.pk for cap in new_caps]

            all_pks = form.cleaned_data['existing_cap_pks'] + new_cap_pks
            all_caps = DayCap.objects.filter(pk__in=all_pks).distinct()

            form.cleaned_data['caps'] = all_caps
            form.cleaned_data['parent'] = form.cleaned_data['parent'].pk

            serializer = serializers.DayCapBulkCreateSerializer(form.cleaned_data)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def delete(self, request):
        form = forms.DayCapBulkDeleteForm(request.data)
        if form.is_valid():
            deleted_pks = list(form.cleaned_data['caps'].values_list('pk', flat=True))
            form.cleaned_data['caps'].delete()
            serializer = serializers.DayCapBulkDeleteSerializer({'caps': deleted_pks})
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)
