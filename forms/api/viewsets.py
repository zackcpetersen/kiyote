from rest_framework import viewsets

from forms.models import Form
from forms.api.serializers import FormSerializer


class FormViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows forms to be viewed.
    """
    queryset = Form.objects.all()
    serializer_class = FormSerializer
