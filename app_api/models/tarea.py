from hashlib import sha256

from django.db import models


class Tarea(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        EN_PROGRESO = "en_progreso", "En progreso"
        COMPLETADA = "completada", "Completada"

    titulo = models.CharField(max_length=150)
    titulo_hash = models.CharField(
        max_length=64,
        unique=True,
        editable=False,
    )
    descripcion = models.TextField(blank=True)
    estado = models.CharField(
        max_length=20,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    fecha_vencimiento = models.DateField(null=True, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado_en"]

    @staticmethod
    def calcular_hash_titulo(titulo):
        titulo_normalizado = " ".join(titulo.split()).casefold()
        return sha256(titulo_normalizado.encode("utf-8")).hexdigest()

    def save(self, *args, **kwargs):
        self.titulo = " ".join(self.titulo.split())
        self.titulo_hash = self.calcular_hash_titulo(self.titulo)

        update_fields = kwargs.get("update_fields")
        if update_fields is not None and "titulo" in update_fields:
            kwargs["update_fields"] = {*update_fields, "titulo_hash"}

        super().save(*args, **kwargs)

    def __str__(self):
        return self.titulo
