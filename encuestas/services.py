from django.db import transaction
from django.db.models import Count

from .models import Encuesta, OpcionEncuesta, VotoEncuesta


def construir_encuestas_para_usuario(usuario, encuestas=None):
    """Devuelve encuestas vigentes enriquecidas con el voto del usuario y estadísticas."""
    if encuestas is None:
        encuestas = list(
            Encuesta.objects.vigentes().con_estadisticas().order_by("-creada_en")
        )
    if not encuestas:
        return []

    votos_por_encuesta = {}
    if usuario and usuario.is_authenticated:
        votos = (
            VotoEncuesta.objects.filter(usuario=usuario, encuesta__in=encuestas)
            .prefetch_related("opciones")
        )
        for voto in votos:
            votos_por_encuesta[voto.encuesta_id] = voto

    for encuesta in encuestas:
        mi_voto = votos_por_encuesta.get(encuesta.pk)
        mis_opciones_ids = (
            {op.pk for op in mi_voto.opciones.all()} if mi_voto else set()
        )
        total = getattr(encuesta, "total_votos", None)
        if total is None:
            total = encuesta.votos.count()
            encuesta.total_votos = total

        opciones_resumen = []
        for opcion in encuesta.opciones.all():
            num_votos = getattr(opcion, "num_votos", 0)
            porcentaje = round((num_votos / total) * 100) if total > 0 else 0
            opciones_resumen.append(
                {
                    "id": opcion.pk,
                    "texto": opcion.texto,
                    "descripcion": opcion.descripcion,
                    "num_votos": num_votos,
                    "porcentaje": porcentaje,
                    "seleccionada": opcion.pk in mis_opciones_ids,
                }
            )

        encuesta.mi_voto = mi_voto
        encuesta.mis_opciones_ids = mis_opciones_ids
        encuesta.opciones_resumen = opciones_resumen

    return encuestas


@transaction.atomic
def registrar_voto(encuesta, usuario, opcion_ids, comentario=""):
    """Registra o actualiza el voto de un socio validando reglas de negocio."""
    if not encuesta.esta_vigente:
        raise ValueError("Esta encuesta ya no está abierta para votar.")

    ids_limpios = []
    for raw_id in opcion_ids:
        try:
            ids_limpios.append(int(raw_id))
        except (TypeError, ValueError):
            continue
    ids_limpios = list(dict.fromkeys(ids_limpios))

    if not ids_limpios:
        raise ValueError("Debes seleccionar al menos una opción para votar.")

    opciones_validas = list(
        OpcionEncuesta.objects.filter(encuesta=encuesta, pk__in=ids_limpios).order_by(
            "orden", "pk"
        )
    )
    if len(opciones_validas) != len(ids_limpios) or not opciones_validas:
        raise ValueError("Alguna de las opciones seleccionadas no es válida.")

    if (
        encuesta.tipo_seleccion == Encuesta.TipoSeleccion.UNICA
        and len(opciones_validas) != 1
    ):
        raise ValueError("Solo puedes seleccionar una opción en esta encuesta.")

    comentario_limpio = (comentario or "").strip()[:500] if encuesta.permitir_comentario else ""

    voto, creado = VotoEncuesta.objects.update_or_create(
        encuesta=encuesta,
        usuario=usuario,
        defaults={"comentario": comentario_limpio},
    )
    voto.opciones.set(opciones_validas)

    total_votos = VotoEncuesta.objects.filter(encuesta=encuesta).count()
    opciones_qs = (
        OpcionEncuesta.objects.filter(encuesta=encuesta)
        .annotate(num_votos=Count("votos", distinct=True))
        .order_by("orden", "pk")
    )
    mis_ids = {op.pk for op in opciones_validas}
    opciones_data = []
    for op in opciones_qs:
        porcentaje = round((op.num_votos / total_votos) * 100) if total_votos > 0 else 0
        opciones_data.append(
            {
                "id": op.pk,
                "texto": op.texto,
                "votos": op.num_votos,
                "porcentaje": porcentaje,
                "seleccionada": op.pk in mis_ids,
            }
        )

    return {
        "creado": creado,
        "total_votos": total_votos,
        "opciones": opciones_data,
        "mi_voto": {
            "opciones_ids": sorted(mis_ids),
            "comentario": voto.comentario,
            "actualizado_en": voto.actualizado_en.isoformat(),
        },
    }


def sanitizar_celda_csv(valor):
    """Neutraliza CSV Formula Injection prefijando caracteres peligrosos."""
    texto = "" if valor is None else str(valor)
    if texto and texto[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + texto
    return texto
