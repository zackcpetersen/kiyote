from itertools import zip_longest


def chunk(iterable, chunksize):
    for segment in zip_longest(*[iter(iterable)] * chunksize,
                               fillvalue=None):
        yield [x for x in segment if x is not None]
