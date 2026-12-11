from django.urls import include, path
from rest_framework.routers import DefaultRouter

from app_api.views import RateLimitedObtainAuthToken, TareaViewSet

router = DefaultRouter()
router.register("tareas", TareaViewSet, basename="tarea")

api_urlpatterns = [
    path(
        "api/token-auth/",
        RateLimitedObtainAuthToken.as_view(),
        name="api-token-auth",
    ),
    path("api/", include(router.urls)),
]
