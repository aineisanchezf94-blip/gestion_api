from django.urls import path

from app_api.views import cerrar_sesion, gestionar_tareas, iniciar_sesion

web_urlpatterns = [
    path("login/", iniciar_sesion, name="login"),
    path("logout/", cerrar_sesion, name="logout"),
    path("tareas/", gestionar_tareas, name="gestionar_tareas"),
]
