from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.fpl_data.throttles import PublicReadThrottle


class VisitView(APIView):
    """Beacon from the frontend (site visit, Instagram banner click). The counting itself is done by the middleware;
    this view only has to exist and answer 204. No authentication: an expired token in the browser
    must not turn a page load into a 401."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [PublicReadThrottle]

    def post(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)
