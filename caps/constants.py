import calendar
import datetime

MONTH_CAP_OPTIONS = [
    (datetime.date(year, month, 1),
     '{} - {}'.format(calendar.month_name[datetime.date(year, month, 1).month],
                      datetime.date(year, month, 1).year)) for
    year in range(datetime.date.today().year, datetime.date.today().year + 6)
    for month in range(1, 13)]
