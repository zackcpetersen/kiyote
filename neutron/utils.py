import string
import random
from itertools import zip_longest


def chunk(iterable, chunksize):
    for segment in zip_longest(*[iter(iterable)] * chunksize,
                               fillvalue=None):
        yield [x for x in segment if x is not None]


def generate_random_value(length):
    char_set = string.ascii_uppercase + string.digits
    char_string = ''
    for index in range(length):
        char_string += random.choice(char_set)
    return char_string
