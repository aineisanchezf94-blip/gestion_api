from hashlib import sha256

from django.db import migrations, models


def calcular_hash_titulo(titulo):
    titulo_normalizado = " ".join(titulo.split()).casefold()
    return sha256(titulo_normalizado.encode("utf-8")).hexdigest()


def llenar_hash_titulo(apps, schema_editor):
    Tarea = apps.get_model("app_api", "Tarea")
    database = schema_editor.connection.alias
    titulos_normalizados = set()

    for tarea in Tarea.objects.using(database).only("pk", "titulo").iterator():
        titulo_normalizado = " ".join(tarea.titulo.split()).casefold()
        if titulo_normalizado in titulos_normalizados:
            raise RuntimeError(
                "Hay títulos de tareas duplicados; resuélvelos antes "
                "de aplicar la restricción."
            )
        titulos_normalizados.add(titulo_normalizado)
        Tarea.objects.using(database).filter(pk=tarea.pk).update(
            titulo_hash=calcular_hash_titulo(tarea.titulo)
        )


class Migration(migrations.Migration):
    dependencies = [
        ("app_api", "0003_producto_fecha"),
    ]

    operations = [
        migrations.AddField(
            model_name="tarea",
            name="titulo_hash",
            field=models.CharField(
                editable=False,
                max_length=64,
                null=True,
            ),
        ),
        migrations.RunPython(
            llenar_hash_titulo,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name="tarea",
            name="titulo_hash",
            field=models.CharField(
                editable=False,
                max_length=64,
                unique=True,
            ),
        ),
    ]
