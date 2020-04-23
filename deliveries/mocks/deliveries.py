from deliveries import types as delivery_types


class MockHttpPostDelivery(delivery_types.HttpPostDelivery):
    post_params = []

    @classmethod
    def post(cls, url, params, headers=None):
        cls.post_params.append({'url': url, 'params': params})
        return 'Successful Lead'
