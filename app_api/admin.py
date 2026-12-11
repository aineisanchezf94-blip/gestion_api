from django.contrib import admin

from app_api.models import Producto, Tarea

admin.site.site_header = "Administración de Gestión de tareas"
admin.site.site_title = "Gestión de tareas"
admin.site.index_title = "Panel administrativo"


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "fecha", "precio")
    search_fields = ("nombre", "descripcion")
    list_filter = ("fecha",)
    date_hierarchy = "fecha"
    readonly_fields = ("creado_en", "actualizado_en")


@admin.register(Tarea)
class TareaAdmin(admin.ModelAdmin):
    list_display = ("id", "titulo", "estado", "fecha_vencimiento", "creado_en")
    search_fields = ("titulo", "descripcion")
    list_filter = ("estado", "fecha_vencimiento")
    date_hierarchy = "creado_en"
    readonly_fields = ("titulo_hash", "creado_en", "actualizado_en")
    fieldsets = (
        (
            "Datos de la tarea",
            {
                "fields": (
                    "titulo",
                    "descripcion",
                    "estado",
                    "fecha_vencimiento",
                )
            },
        ),
        (
            "Metadatos",
            {
                "fields": (
                    "titulo_hash",
                    "creado_en",
                    "actualizado_en",
                )
            },
        ),
    )
