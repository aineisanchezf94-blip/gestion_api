from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseNotAllowed
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from app_api.forms import TareaForm, TareaLoginForm
from app_api.models import Tarea


def iniciar_sesion(request):
    if request.user.is_authenticated:
        return redirect("gestionar_tareas")

    next_url = request.POST.get("next") or request.GET.get("next", "")
    form = TareaLoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        if url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)
        return redirect("gestionar_tareas")

    return render(
        request,
        "app_api/login.html",
        {"form": form, "next": next_url},
    )


def cerrar_sesion(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    logout(request)
    messages.info(request, "Has cerrado sesión.")
    return redirect("login")


@login_required(login_url="login")
def gestionar_tareas(request):
    if request.method == "POST":
        form = TareaForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "La tarea se guardó correctamente.")
            return redirect("gestionar_tareas")
    else:
        form = TareaForm()

    context = {
        "form": form,
        "tareas": Tarea.objects.all()[:5],
        "total_tareas": Tarea.objects.count(),
        "tareas_pendientes": Tarea.objects.filter(
            estado=Tarea.Estado.PENDIENTE
        ).count(),
        "estados": Tarea.Estado.choices,
    }
    return render(request, "app_api/tareas.html", context)


def inicio(request):
    context = {
        "total_tareas": Tarea.objects.count(),
        "tareas_pendientes": Tarea.objects.filter(
            estado=Tarea.Estado.PENDIENTE
        ).count(),
        "tareas_completadas": Tarea.objects.filter(
            estado=Tarea.Estado.COMPLETADA
        ).count(),
    }
    return render(request, "app_api/inicio.html", context)
