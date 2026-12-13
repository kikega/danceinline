import csv
import os
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from core.models import Configuracion

from .forms import EncuestaForm, OpcionEncuestaEditFormSet, OpcionEncuestaFormSet
from .models import Encuesta, VotoEncuesta
from .services import registrar_voto, sanitizar_celda_csv


def admin_required(view_func):
    """Permite el acceso únicamente a administradores (staff o superuser)."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not (request.user.is_staff or request.user.is_superuser):
            raise PermissionDenied(
                "Solo los administradores pueden gestionar las encuestas."
            )
        return view_func(request, *args, **kwargs)

    return _wrapped


def _next_seguro(request, default="/#encuestas"):
    candidato = request.POST.get("next") or request.GET.get("next") or default
    if url_has_allowed_host_and_scheme(candidato, allowed_hosts={request.get_host()}):
        return candidato
    return default


def _es_peticion_json(request):
    return (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "application/json" in request.headers.get("Accept", "")
    )


@login_required
@require_POST
def votar_view(request, pk):
    """Registra o actualiza el voto de un socio registrado."""
    encuesta = get_object_or_404(Encuesta, pk=pk)
    opcion_ids = request.POST.getlist("opciones")
    comentario = request.POST.get("comentario", "")

    try:
        resultado = registrar_voto(
            encuesta=encuesta,
            usuario=request.user,
            opcion_ids=opcion_ids,
            comentario=comentario,
        )
    except ValueError as exc:
        if _es_peticion_json(request):
            return JsonResponse({"ok": False, "error": str(exc)}, status=400)
        messages.error(request, str(exc))
        return redirect(_next_seguro(request))

    mensaje = (
        "¡Voto registrado! Gracias por participar."
        if resultado["creado"]
        else "Hemos actualizado tu voto correctamente."
    )

    if _es_peticion_json(request):
        return JsonResponse(
            {
                "ok": True,
                "mensaje": mensaje,
                "total_votos": resultado["total_votos"],
                "mostrar_resultados": encuesta.mostrar_resultados,
                "opciones": resultado["opciones"] if encuesta.mostrar_resultados else [],
                "mi_voto": resultado["mi_voto"],
            }
        )

    messages.success(request, mensaje)
    return redirect(_next_seguro(request))


@login_required
def descargar_pdf_view(request, pk):
    """Sirve el PDF informativo solo a socios registrados (encuesta vigente o admin)."""
    encuesta = get_object_or_404(Encuesta, pk=pk)
    es_admin = request.user.is_staff or request.user.is_superuser
    if not encuesta.archivo_pdf:
        raise Http404("Esta encuesta no tiene ningún documento PDF adjunto.")
    if not encuesta.esta_vigente and not es_admin:
        raise Http404("El documento ya no está disponible.")

    try:
        archivo = encuesta.archivo_pdf.open("rb")
    except OSError as exc:
        raise Http404("No se encontró el archivo PDF en el servidor.") from exc

    base_nombre = slugify(encuesta.nombre_pdf or encuesta.titulo) or f"encuesta-{encuesta.pk}"
    ext = os.path.splitext(encuesta.archivo_pdf.name)[1].lower() or ".pdf"
    nombre_descarga = f"{base_nombre}{ext}"

    response = FileResponse(
        archivo,
        content_type="application/pdf",
        as_attachment=bool(request.GET.get("descargar")),
        filename=nombre_descarga,
    )
    response["X-Content-Type-Options"] = "nosniff"
    return response


@admin_required
def panel_lista_view(request):
    """Página principal de gestión de encuestas para administradores."""
    todas = list(Encuesta.objects.con_estadisticas().order_by("-creada_en"))

    kpis = {
        "activas": sum(1 for e in todas if e.esta_vigente),
        "total": len(todas),
        "votos": sum(e.total_votos for e in todas),
        "con_quedada": sum(1 for e in todas if e.quedada_id is not None),
    }

    estado = request.GET.get("estado", "").strip()
    categoria = request.GET.get("categoria", "").strip()
    q = request.GET.get("q", "").strip()

    encuestas_filtradas = todas
    if estado in {"activa", "programada", "finalizada", "inactiva"}:
        encuestas_filtradas = [
            e for e in encuestas_filtradas if e.estado_clave == estado
        ]
    if categoria in dict(Encuesta.Categoria.choices):
        encuestas_filtradas = [
            e for e in encuestas_filtradas if e.categoria == categoria
        ]
    if q:
        q_lower = q.lower()
        encuestas_filtradas = [
            e
            for e in encuestas_filtradas
            if q_lower in e.titulo.lower()
            or q_lower in (e.descripcion or "").lower()
            or (e.quedada and q_lower in e.quedada.titulo.lower())
        ]

    return render(
        request,
        "encuestas/panel_lista.html",
        {
            "config": Configuracion.cargar(),
            "encuestas": encuestas_filtradas,
            "kpis": kpis,
            "filtro_estado": estado,
            "filtro_categoria": categoria,
            "filtro_q": q,
            "categorias": Encuesta.Categoria.choices,
        },
    )


@admin_required
def panel_crear_view(request):
    """Creación de una nueva encuesta con sus opciones y PDF opcional."""
    if request.method == "POST":
        form = EncuestaForm(request.POST, request.FILES)
        formset = OpcionEncuestaFormSet(request.POST, prefix="opciones")
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                encuesta = form.save(commit=False)
                encuesta.creada_por = request.user
                encuesta.save()
                formset.instance = encuesta
                formset.save()
            messages.success(
                request, f"Encuesta «{encuesta.titulo}» creada correctamente."
            )
            return redirect("encuestas:panel_lista")
    else:
        form = EncuestaForm()
        formset = OpcionEncuestaFormSet(prefix="opciones")

    return render(
        request,
        "encuestas/panel_form.html",
        {
            "config": Configuracion.cargar(),
            "form": form,
            "formset": formset,
            "es_edicion": False,
            "encuesta": None,
            "total_votos": 0,
        },
    )


@admin_required
def panel_editar_view(request, pk):
    """Modificación de una encuesta existente y sus opciones."""
    encuesta = get_object_or_404(Encuesta, pk=pk)
    total_votos = encuesta.votos.count()

    if request.method == "POST":
        form = EncuestaForm(request.POST, request.FILES, instance=encuesta)
        formset = OpcionEncuestaEditFormSet(
            request.POST, instance=encuesta, prefix="opciones"
        )
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                form.save()
                formset.save()
            messages.success(
                request, f"Cambios guardados en «{encuesta.titulo}»."
            )
            return redirect("encuestas:panel_lista")
    else:
        form = EncuestaForm(instance=encuesta)
        formset = OpcionEncuestaEditFormSet(instance=encuesta, prefix="opciones")

    return render(
        request,
        "encuestas/panel_form.html",
        {
            "config": Configuracion.cargar(),
            "form": form,
            "formset": formset,
            "es_edicion": True,
            "encuesta": encuesta,
            "total_votos": total_votos,
        },
    )


@admin_required
def panel_resultados_view(request, pk):
    """Resultados detallados por opción y tabla de respuestas por socio."""
    encuesta = get_object_or_404(Encuesta.objects.con_estadisticas(), pk=pk)
    total_votos = encuesta.total_votos

    opciones_resumen = []
    for opcion in encuesta.opciones.all():
        porcentaje = (
            round((opcion.num_votos / total_votos) * 100) if total_votos > 0 else 0
        )
        opciones_resumen.append(
            {
                "id": opcion.pk,
                "texto": opcion.texto,
                "descripcion": opcion.descripcion,
                "num_votos": opcion.num_votos,
                "porcentaje": porcentaje,
            }
        )

    votos = (
        VotoEncuesta.objects.filter(encuesta=encuesta)
        .select_related("usuario")
        .prefetch_related("opciones")
        .order_by("-actualizado_en")
    )

    return render(
        request,
        "encuestas/panel_resultados.html",
        {
            "config": Configuracion.cargar(),
            "encuesta": encuesta,
            "total_votos": total_votos,
            "opciones_resumen": opciones_resumen,
            "votos": votos,
        },
    )


@admin_required
def panel_exportar_csv_view(request, pk):
    """Exporta las respuestas de la encuesta en CSV compatible con Excel (UTF-8 BOM)."""
    encuesta = get_object_or_404(Encuesta, pk=pk)
    votos = (
        VotoEncuesta.objects.filter(encuesta=encuesta)
        .select_related("usuario")
        .prefetch_related("opciones")
        .order_by("usuario__nombre", "usuario__email")
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        f'attachment; filename="encuesta-{encuesta.pk}-respuestas.csv"'
    )
    response["X-Content-Type-Options"] = "nosniff"
    response.write("\ufeff")

    writer = csv.writer(response, delimiter=";")
    writer.writerow(
        [
            "Nombre",
            "Email",
            "Opciones seleccionadas",
            "Comentario / Observaciones",
            "Fecha de voto",
        ]
    )

    for voto in votos:
        opciones_txt = ", ".join(op.texto for op in voto.opciones.all())
        fecha_local = timezone.localtime(voto.actualizado_en).strftime(
            "%d/%m/%Y %H:%M"
        )
        writer.writerow(
            [
                sanitizar_celda_csv(voto.usuario.get_full_name()),
                sanitizar_celda_csv(voto.usuario.email),
                sanitizar_celda_csv(opciones_txt),
                sanitizar_celda_csv(voto.comentario),
                sanitizar_celda_csv(fecha_local),
            ]
        )

    return response


@admin_required
@require_POST
def panel_toggle_activa_view(request, pk):
    """Activa o desactiva rápidamente una encuesta."""
    encuesta = get_object_or_404(Encuesta, pk=pk)
    encuesta.activa = not encuesta.activa
    encuesta.save(update_fields=["activa", "actualizada_en"])
    estado_txt = "activada" if encuesta.activa else "desactivada"
    messages.success(request, f"Encuesta «{encuesta.titulo}» {estado_txt}.")
    return redirect("encuestas:panel_lista")


@admin_required
@require_POST
def panel_eliminar_view(request, pk):
    """Elimina una encuesta y sus votos asociados."""
    encuesta = get_object_or_404(Encuesta, pk=pk)
    titulo = encuesta.titulo
    encuesta.delete()
    messages.success(request, f"Encuesta «{titulo}» eliminada.")
    return redirect("encuestas:panel_lista")
