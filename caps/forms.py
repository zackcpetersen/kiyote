import datetime

from django import forms

from caps.models import Caps, DayCap


class CapsForm(forms.Form):
    date = forms.DateField(required=False)
    months = forms.IntegerField(required=False, min_value=1)


class DayCapBulkCreateForm(forms.Form):
    parent = forms.ModelChoiceField(queryset=Caps.objects.all())
    dates = forms.CharField()
    limit = forms.IntegerField(min_value=0)

    def clean_dates(self):
        raw_dates = self.cleaned_data['dates'].replace(' ', '').split(',')
        try:
            dates = [datetime.datetime.strptime(date, '%Y-%m-%d').date() for date in raw_dates]
            return dates
        except ValueError as e:
            return self.add_error('dates', e)
        except Exception as e:
            return self.add_error('dates', e)

    def clean(self):
        if not self.errors:
            self.cleaned_data['existing_caps'] = DayCap.objects.filter(
                parent=self.cleaned_data['parent'],
                date__in=self.cleaned_data['dates']).distinct()
            existing_dates = self.cleaned_data['existing_caps'].values_list('date', flat=True)
            self.cleaned_data['new_dates'] = set(self.cleaned_data['dates']) - set(existing_dates)
            self.cleaned_data['existing_cap_pks'] = list(self.cleaned_data['existing_caps'].values_list('pk', flat=True))


class DayCapBulkDeleteForm(forms.Form):
    caps = forms.CharField()

    def clean_caps(self):
        if not isinstance(self.data['caps'], list):
            return self.add_error('caps', 'Must pass a list of day cap pks')
        existing_caps = DayCap.objects.none()
        try:
            existing_caps = DayCap.objects.filter(pk__in=self.data['caps'])
        except ValueError as e:
            self.add_error('caps', e)
        if len(self.data['caps']) > len(existing_caps):
            cleaned_pks = existing_caps.values_list('pk', flat=True)
            invalid = set(self.data['caps']) - set(cleaned_pks)
            msg = '{} are invalid daycap ids'.format(invalid)
            return self.add_error('caps', msg)
        return existing_caps
