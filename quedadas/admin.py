from django.contrib import admin

from .models import MediaQuedada, Quedada


class MediaQuedadaInline(admin.TabularInline):
    model = MediaQuedada
    extra = 1
    fields = ("tipo", "archivo", "titulo", "orden", "publicado")


@admin.register(Quedada)
class QuedadaAdmin(admin.ModelAdmin):
    list_display = ("titulo", "fecha", "hora", "lugar", "destacada", "publicado")
    list_filter = ("publicado", "destacada", "fecha")
    list_editable = ("destacada", "publicado")
    search_fields = ("titulo", "lugar", "info_adicional")
    date_hierarchy = "fecha"
    inlines = [MediaQuedadaInline]
    fieldsets = (
        (None, {"fields": ("titulo", "fecha", "hora")}),
        ("Ubicación", {"fields": ("lugar", "direccion", "mapa_url")}),
        ("Detalles", {"fields": ("info_adicional",)}),
        ("Publicación", {"fields": ("destacada", "publicado")}),
    )
