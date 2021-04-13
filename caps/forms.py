import datetime

from django import forms

from caps.models import Caps, DayCap


class CapsForm(forms.Form):
    date = forms.DateField(required=False)
    months = forms.IntegerField(required=False, min_value=1)


class DayCapBulkForm(forms.Form):
    parent = forms.ModelChoiceField(queryset=Caps.objects.all())
    dates = forms.CharField()
    limit = forms.IntegerField(min_value=1)

    def clean_dates(self):
        raw_dates = self.cleaned_data['dates'].replace(' ', '').split(',')
        try:
            dates = [datetime.datetime.strptime(date, '%Y-%m-%d').date() for date in raw_dates]
            return dates
        except ValueError as e:
            return self.add_error('dates', e)

    def clean(self):
        self.cleaned_data['existing_caps'] = DayCap.objects.filter(
            parent=self.cleaned_data['parent'],
            date__in=self.cleaned_data['dates']).distinct()
        existing_dates = self.cleaned_data['existing_caps'].values_list('date', flat=True)
        self.cleaned_data['new_dates'] = set(self.cleaned_data['dates']) - set(existing_dates)
        self.cleaned_data['existing_cap_pks'] = list(self.cleaned_data['existing_caps'].values_list('pk', flat=True))
