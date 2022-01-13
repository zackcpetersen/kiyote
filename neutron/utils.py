import base64
import csv
import datetime
import string
import random
from itertools import zip_longest

from django.http import QueryDict


def chunk(iterable, chunksize):
    for segment in zip_longest(*[iter(iterable)] * chunksize, fillvalue=None):
        yield [x for x in segment if x is not None]


def generate_random_value(length):
    char_set = string.ascii_uppercase + string.digits
    char_string = ''
    for index in range(length):
        char_string += random.choice(char_set)
    return char_string


def hash_obj(obj):
    """
    When hashing for internal and api responses, pass '{}{}'.format(product.id, offer.id) as obj
    """
    hashed = hash(obj)
    if isinstance(hashed, int):
        hashed = abs(hashed)
    return str(hashed)


def base64_encode(raw_str):
    byte_str = raw_str.encode('ascii')
    return base64.b64encode(byte_str)


def csv_parse_to_dict(csv_field, extra_fields=None, is_file=False):
    """
    For parsing .csv files or csv content into dictionaries
    """
    if is_file:
        csv_parser = csv.DictReader(csv_field.read().decode('utf-8').splitlines(), delimiter=',')
    else:
        csv_parser = csv.DictReader(csv_field.decode('utf-8').splitlines(), delimiter=',')
    if extra_fields:
        csv_dict_list = list()
        for row in csv_parser:
            csv_dict_list.append({**row, **extra_fields})
        return csv_dict_list
    return csv_parser


def dict_to_query_dict(dictionary):
    query_dict = QueryDict('', mutable=True)
    query_dict.update(dictionary)
    return query_dict


def datetime_converter(field):
    if isinstance(field, datetime.datetime):
        return field.__str__()
