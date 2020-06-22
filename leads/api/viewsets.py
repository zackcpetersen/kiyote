from rest_framework.authentication import SessionAuthentication, BasicAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views, viewsets
from rest_framework.response import Response

from leads.constants import INTERNAL_SCRUB_ORDER
from leads.controllers import LeadStageController
from leads.forms import LeadSubmitForm
from leads.models import Lead, Reason, RegexPieces, TransactionReasonMapping
from leads.api.serializers import ReasonSerializer, RegexPiecesSerializer, TransactionReasonMappingSerializer


class SubmissionView(views.APIView):
    authentication_classes = [SessionAuthentication, BasicAuthentication]

    def post(self, request):
        form = LeadSubmitForm(request.data)
        if form.is_valid():
            # CREATE LEAD
            lead = Lead.objects.create(
                offer=form.cleaned_data.get('offer'),
                campaign=form.cleaned_data.get('campaign'),
                data=request.data)

            #change to syncrenous stages only
            stages = INTERNAL_SCRUB_ORDER
            controller = LeadStageController(lead=lead, stages=stages)
            successful = controller.execute_stages(False)
            if successful:
                return Response(status=200)
            else:
                return Response(status=400)

        else:
            print("INVALID")

            return Response(status=400, data=form.errors)


class ReasonViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Reason.objects.all()
    serializer_class = ReasonSerializer


class RegexPiecesViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = RegexPieces.objects.all()
    serializer_class = RegexPiecesSerializer


class TransactionReasonMappingViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = TransactionReasonMapping.objects.all()
    serializer_class = TransactionReasonMappingSerializer
