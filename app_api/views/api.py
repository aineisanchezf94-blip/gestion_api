from rest_framework import viewsets
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.renderers import JSONRenderer
from rest_framework.throttling import AnonRateThrottle

from app_api.models import Tarea
from app_api.renderers import TareaBrowsableAPIRenderer
from app_api.serializers import TareaSerializer


class TareaViewSet(viewsets.ModelViewSet):
    queryset = Tarea.objects.all()
    serializer_class = TareaSerializer
    renderer_classes = [JSONRenderer, TareaBrowsableAPIRenderer]


class TokenAuthRateThrottle(AnonRateThrottle):
    scope = "token_auth"


class RateLimitedObtainAuthToken(ObtainAuthToken):
    throttle_classes = [TokenAuthRateThrottle]
