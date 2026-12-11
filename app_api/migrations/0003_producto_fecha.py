from datetime import date

from django.db import migrations, models


def backfill_producto_fecha(apps, schema_editor):
    Producto = apps.get_model("app_api", "Producto")
    for producto in Producto.objects.using(schema_editor.connection.alias).filter(
        fecha__isnull=True
    ).iterator():
        fecha = producto.creado_en.date() if producto.creado_en else date.today()
        Producto.objects.using(schema_editor.connection.alias).filter(
            pk=producto.pk
        ).update(fecha=fecha)


class Migration(migrations.Migration):
    dependencies = [
        ("app_api", "0002_producto"),
    ]

    operations = [
        migrations.AddField(
            model_name="producto",
            name="fecha",
            field=models.DateField(blank=True, null=True),
        ),
        migrations.RunPython(
            backfill_producto_fecha,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name="producto",
            name="fecha",
            field=models.DateField(),
        ),
    ]
