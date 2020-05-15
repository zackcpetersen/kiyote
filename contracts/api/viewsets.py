import datetime
import copy

from rest_framework import views
from rest_framework.response import Response

from caps.controllers import ContractCapsCalendarController
from contracts.forms import ContractRelationCapsForm
from contracts.models import ContractRelation


class ContractRelationCalendar(ContractCapsCalendarController, views.APIView):
    def get(self, request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'contract_relation': pk})
        form = ContractRelationCapsForm(data=data)
        if form.is_valid():
            contract_relation = form.cleaned_data.get('contract_relation')
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(contract_relation, months, date)
            # need to add contract is_capped on this level - new serializer?
            return Response({"month_caps": serializer.data})

    def sold_leads_query(self, months, contract_relation, date):
        day = ContractRelation.objects.get(
            pk=contract_relation.pk).sold_leads_by_day_queryset(months, date)
        month = ContractRelation.objects.get(
            pk=contract_relation.pk).sold_leads_by_month_queryset(months, date)

        day_leads = self.queryset_to_dict(day, ['sold_date', 'leads'])
        month_leads = self.queryset_to_dict(month, ['sold_date', 'leads'])

        return day_leads, month_leads
