from django.contrib import admin

from .models import Encuesta, OpcionEncuesta, VotoEncuesta


class OpcionEncuestaInline(admin.TabularInline):
    model = OpcionEncuesta
    extra = 2
    fields = ("texto", "descripcion", "orden")


@admin.register(Encuesta)
class EncuestaAdmin(admin.ModelAdmin):
    list_display = (
        "titulo",
        "categoria",
        "tipo_seleccion",
        "quedada",
        "activa",
        "fecha_fin",
        "creada_en",
    )
    list_filter = ("activa", "categoria", "tipo_seleccion", "creada_en")
    list_editable = ("activa",)
    search_fields = ("titulo", "descripcion")
    inlines = [OpcionEncuestaInline]
    fieldsets = (
        (None, {"fields": ("titulo", "categoria", "descripcion", "quedada", "tipo_seleccion")}),
        ("Documento informativo", {"fields": ("archivo_pdf", "nombre_pdf")}),
        (
            "Vigencia y comportamiento",
            {
                "fields": (
                    "activa",
                    "fecha_inicio",
                    "fecha_fin",
                    "mostrar_resultados",
                    "permitir_comentario",
                    "etiqueta_comentario",
                )
            },
        ),
    )


@admin.register(VotoEncuesta)
class VotoEncuestaAdmin(admin.ModelAdmin):
    list_display = ("encuesta", "usuario", "actualizado_en")
    list_filter = ("encuesta", "actualizado_en")
    search_fields = ("usuario__email", "usuario__nombre", "comentario")
    readonly_fields = ("encuesta", "usuario", "opciones", "comentario", "creado_en", "actualizado_en")

    def has_add_permission(self, request):
        return False
