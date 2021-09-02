class MockRequest:
    def __init__(self, headers=None, data=None, get=None):
        self.headers = headers
        self.data = data
        self.GET = get


class MockResponse:
    def __init__(self, response_text=None, request=None):
        self.text = response_text
        self.request = request
