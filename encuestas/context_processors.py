from .models import Encuesta


def encuestas_nav(request):
    """Contexto global ligero para enlaces de encuestas en navbar y footer."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {
            "encuestas_activas_count": 0,
            "es_admin_encuestas": False,
        }
    return {
        "encuestas_activas_count": Encuesta.objects.vigentes().count(),
        "es_admin_encuestas": bool(user.is_staff or user.is_superuser),
    }
