import datetime
import csv
from typing import Dict, List

from django.http import HttpResponse


class GenerateCSVController:
    def __init__(self, headers: List[str], rows: List[Dict[str, str]], filename: str = None):
        self.headers = headers
        self.rows = rows
        self.filename = filename if filename else 'analytics_export_{}.csv'.format(datetime.date.today())

    def create_csv(self):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename={}'.format(self.filename)
        writer = csv.writer(response)
        writer.writerow(self.headers)

        for row in self.rows:
            writer.writerow(row)
        return response
