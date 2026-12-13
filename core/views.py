from datetime import date

from django.shortcuts import render

from .models import Configuracion, Enlace
from .rendering import render_landing

FECHA_LEGAL_DEFECTO = date(2026, 12, 13)


def landing(request):
    """Página única: hero, dónde estamos, quedadas, acceso y footer."""
    return render_landing(request)


def _contexto_legal(request, pagina_activa):
    """Contexto común para las páginas legales (LSSI-CE, RGPD y LOPDGDD)."""
    config = Configuracion.cargar()
    return {
        "config": config,
        "enlaces": Enlace.objects.all()[:6],
        "pagina_legal_activa": pagina_activa,
        "dominio_actual": (config.dominio_web or "").strip() or request.get_host(),
        "fecha_legal": config.fecha_actualizacion_legal or FECHA_LEGAL_DEFECTO,
        "user_autenticado": request.user.is_authenticated,
    }


def aviso_legal(request):
    """Aviso Legal conforme al Art. 10 de la LSSI-CE (Ley 34/2002)."""
    return render(
        request,
        "core/legal/aviso_legal.html",
        _contexto_legal(request, "aviso_legal"),
    )


def politica_privacidad(request):
    """Política de Privacidad conforme al RGPD (UE 2016/679) y LOPDGDD (LO 3/2018)."""
    return render(
        request,
        "core/legal/politica_privacidad.html",
        _contexto_legal(request, "politica_privacidad"),
    )


def politica_cookies(request):
    """Política de Cookies conforme al Art. 22.2 LSSI-CE, ePrivacy y Guía AEPD."""
    return render(
        request,
        "core/legal/politica_cookies.html",
        _contexto_legal(request, "politica_cookies"),
    )
