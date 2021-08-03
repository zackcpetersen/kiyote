import datetime
import pytz

from django import forms


class BillingDateForm(forms.Form):
    start_date = forms.DateTimeField(required=False)
    end_date = forms.DateTimeField(required=False)

    def clean(self):
        today = datetime.datetime.now(tz=pytz.UTC)
        if not self.data.get('start_date'):
            self.cleaned_data['start_date'] = today.replace(day=1)
        if not self.data.get('end_date'):
            # TODO test this returns the last day of the month
            start = self.cleaned_data['start_date']
            first_day_next_month = start.replace(month=start.month + 1)
            self.cleaned_data['end_date'] = first_day_next_month
        if self.cleaned_data['start_date'] > self.cleaned_data['end_date']:
            self.add_error('start_date', 'Start date must be before end date')

        self.cleaned_data['start_date'] = self.start_of_day(self.cleaned_data['start_date'])
        self.cleaned_data['end_date'] = self.start_of_day(self.cleaned_data['end_date'])

    @staticmethod
    def start_of_day(date_time):
        return date_time.replace(hour=0, minute=0, second=0, microsecond=0)
