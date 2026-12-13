"""Renderizado de la landing pública y secciones privadas para socios."""

from django.shortcuts import render

from .models import Configuracion, Enlace, Lugar
from encuestas.services import construir_encuestas_para_usuario
from quedadas.models import MediaQuedada, Quedada


def build_context(request):
    """Contexto común de la landing: datos gestionados desde el admin."""
    user = request.user
    lugares = Lugar.objects.filter(activo=True)
    proximas = list(
        Quedada.objects.publicadas().proximas().order_by("fecha", "hora")[:4]
    )

    medias = []
    encuestas_activas = []
    encuestas_por_quedada = {}

    if user.is_authenticated:
        medias = MediaQuedada.objects.activos()
        encuestas_activas = construir_encuestas_para_usuario(user)
        for encuesta in encuestas_activas:
            if encuesta.quedada_id:
                encuestas_por_quedada.setdefault(encuesta.quedada_id, []).append(
                    encuesta
                )

    for quedada in proximas:
        quedada.encuestas_activas_lista = encuestas_por_quedada.get(quedada.pk, [])

    quedada_proxima = proximas[0] if proximas else None
    otras_quedadas = proximas[1:] if len(proximas) > 1 else []

    abrir_encuesta_id = ""
    if user.is_authenticated:
        raw_encuesta = (request.GET.get("encuesta") or "").strip()
        if raw_encuesta.isdigit():
            abrir_encuesta_id = raw_encuesta

    return {
        "config": Configuracion.cargar(),
        "lugares": lugares,
        "quedada_proxima": quedada_proxima,
        "proximas_quedadas": proximas,
        "otras_quedadas": otras_quedadas,
        "medias": medias,
        "galeria_data": galeria_data(medias) if user.is_authenticated else [],
        "encuestas_activas": encuestas_activas,
        "abrir_encuesta_id": abrir_encuesta_id,
        "enlaces": Enlace.objects.all()[:6],
        "user_autenticado": user.is_authenticated,
    }


def galeria_data(medias):
    """Serializa las medias para el modal de galería ({tipo, src, titulo})."""
    return [
        {
            "tipo": media.tipo,
            "src": media.archivo.url,
            "titulo": media.titulo or f"{media.get_tipo_display()} de {media.quedada}",
        }
        for media in medias
    ]


def render_landing(request, *, extra=None):
    """Renderiza la landing principal."""
    context = build_context(request)
    if extra:
        context.update(extra)
    return render(request, "core/landing.html", context)
