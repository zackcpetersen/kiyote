import urllib.parse


def parse_request_body(request_body):
    try:
        return urllib.parse.parse_qs(request_body)
    except AttributeError:
        return request_body
