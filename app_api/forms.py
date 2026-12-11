from django import forms
from django.contrib.auth.forms import AuthenticationForm

from app_api.models import Tarea


class TareaLoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Usuario",
        error_messages={"required": "Ingresa tu nombre de usuario."},
    )
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput,
        error_messages={"required": "Ingresa tu contraseña."},
    )
    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "El usuario o la contraseña no son correctos.",
    }


class TareaForm(forms.ModelForm):
    def clean_titulo(self):
        titulo = " ".join(self.cleaned_data["titulo"].split())
        titulo_hash = Tarea.calcular_hash_titulo(titulo)
        if Tarea.objects.filter(titulo_hash=titulo_hash).exists():
            raise forms.ValidationError(
                "Ya existe una tarea con ese título."
            )
        return titulo

    class Meta:
        model = Tarea
        fields = ["titulo", "descripcion", "estado", "fecha_vencimiento"]
        labels = {
            "titulo": "Título",
            "descripcion": "Descripción",
            "estado": "Estado",
            "fecha_vencimiento": "Fecha de vencimiento",
        }
        error_messages = {
            "titulo": {"required": "Este campo es obligatorio."},
        }
        widgets = {
            "titulo": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Ej.: Preparar entrega",
                    "autofocus": True,
                }
            ),
            "descripcion": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "placeholder": "Agrega detalles (opcional)",
                    "rows": 4,
                }
            ),
            "estado": forms.Select(attrs={"class": "custom-select"}),
            "fecha_vencimiento": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
        }
