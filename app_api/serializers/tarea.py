from rest_framework import serializers

from app_api.models import Tarea


class TareaSerializer(serializers.ModelSerializer):
    def validate_titulo(self, value):
        titulo = " ".join(value.split())
        duplicates = Tarea.objects.filter(
            titulo_hash=Tarea.calcular_hash_titulo(titulo)
        )
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                "Ya existe una tarea con ese título."
            )
        return titulo

    class Meta:
        model = Tarea
        fields = [
            "id",
            "titulo",
            "descripcion",
            "estado",
            "fecha_vencimiento",
            "creado_en",
            "actualizado_en",
        ]
        read_only_fields = ["id", "creado_en", "actualizado_en"]
