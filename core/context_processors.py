from .models import Configuracion


def club_config(request):
    """Contexto global con la configuración del club (contacto y datos legales)."""
    return {
        "config": Configuracion.cargar(),
    }
