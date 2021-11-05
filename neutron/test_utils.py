class MockRequest:
    def __init__(self, headers=None, data=None, get=None):
        self.headers = headers
        self.data = data
        self.GET = get


class MockResponse:
    def __init__(self, response_text=None, request=None, status_code=None):
        self.text = response_text
        self.request = request
        self.status_code = status_code

    def json(self):
        return self.request
