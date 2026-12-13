from django.contrib import admin

from .models import Configuracion, Enlace, Lugar

admin.site.site_header = "Dance Inline Alicante — Administración"
admin.site.site_title = "Dance Inline Alicante"
admin.site.index_title = "Panel del club"


@admin.register(Configuracion)
class ConfiguracionAdmin(admin.ModelAdmin):
    """Singleton: solo existe un registro de configuración."""

    list_display = ("nombre_club", "email", "telefono", "dias_practica")
    fieldsets = (
        (
            "Identidad y contacto",
            {"fields": ("nombre_club", "email", "telefono", "dias_practica")},
        ),
        (
            "Redes sociales",
            {"fields": ("instagram_url", "facebook_url", "youtube_url", "tiktok_url")},
        ),
        (
            "Datos legales (LSSI-CE y RGPD/LOPDGDD)",
            {
                "fields": (
                    "titular_legal",
                    "nif_cif",
                    "domicilio_legal",
                    "registro_asociacion",
                    "dominio_web",
                    "fecha_actualizacion_legal",
                ),
                "description": (
                    "Estos datos se muestran automáticamente en el Aviso Legal, "
                    "la Política de Privacidad y la Política de Cookies."
                ),
            },
        ),
    )

    def has_add_permission(self, request):
        return not Configuracion.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Lugar)
class LugarAdmin(admin.ModelAdmin):
    list_display = ("nombre", "ciudad", "horario", "orden", "activo")
    list_editable = ("orden", "activo")
    search_fields = ("nombre", "direccion", "ciudad")
    fieldsets = (
        (None, {"fields": ("nombre", "descripcion", "imagen")}),
        ("Ubicación", {"fields": ("direccion", "ciudad", "mapa_url")}),
        ("Publicación", {"fields": ("horario", "orden", "activo")}),
    )


admin.site.register(Enlace)
