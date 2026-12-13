from django.conf import settings
from django.db import models
from django.db.models import Count, Prefetch, Q
from django.utils import timezone

from .validators import validar_archivo_pdf


class EncuestaQuerySet(models.QuerySet):
    def vigentes(self, ahora=None):
        """Encuestas activas y dentro de su ventana de fechas."""
        ahora = ahora or timezone.now()
        return self.filter(activa=True).filter(
            Q(fecha_inicio__isnull=True) | Q(fecha_inicio__lte=ahora),
            Q(fecha_fin__isnull=True) | Q(fecha_fin__gte=ahora),
        )

    def con_estadisticas(self):
        """Precarga relaciones y anota totales de votos sin consultas N+1."""
        opciones_qs = OpcionEncuesta.objects.annotate(
            num_votos=Count("votos", distinct=True)
        ).order_by("orden", "pk")
        return (
            self.select_related("quedada", "creada_por")
            .annotate(total_votos=Count("votos", distinct=True))
            .prefetch_related(Prefetch("opciones", queryset=opciones_qs))
        )


class Encuesta(models.Model):
    """Encuesta exclusiva para socios (menús, viajes, encuentros, etc.)."""

    class Categoria(models.TextChoices):
        MENU = "menu", "Comida / Cena (Menú)"
        VIAJE = "viaje", "Viaje / Excursión"
        ENCUENTRO = "encuentro", "Encuentro / Evento"
        GENERAL = "general", "Otra encuesta"

    class TipoSeleccion(models.TextChoices):
        UNICA = "unica", "Selección única (una opción)"
        MULTIPLE = "multiple", "Selección múltiple (varias opciones)"

    titulo = models.CharField(
        "título",
        max_length=160,
        help_text="Ej.: Elección de menú para la cena de Navidad.",
    )
    descripcion = models.TextField(
        "descripción",
        blank=True,
        help_text="Explica brevemente el motivo de la encuesta o instrucciones.",
    )
    categoria = models.CharField(
        "categoría",
        max_length=20,
        choices=Categoria.choices,
        default=Categoria.GENERAL,
    )
    tipo_seleccion = models.CharField(
        "tipo de selección",
        max_length=10,
        choices=TipoSeleccion.choices,
        default=TipoSeleccion.UNICA,
    )
    quedada = models.ForeignKey(
        "quedadas.Quedada",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="encuestas",
        verbose_name="quedada asociada",
        help_text="Opcional. Si se vincula, aparecerá un popup de la encuesta en la tarjeta de esa quedada.",
    )
    archivo_pdf = models.FileField(
        "documento PDF informativo",
        upload_to="encuestas/pdfs/%Y/%m/",
        blank=True,
        validators=[validar_archivo_pdf],
        help_text="Opcional. Menú, programa del viaje o detalles del evento en formato PDF (máx. 10 MB).",
    )
    nombre_pdf = models.CharField(
        "título del documento PDF",
        max_length=120,
        blank=True,
        help_text="Opcional. Ej.: Ver menú completo (PDF) o Programa del viaje.",
    )
    permitir_comentario = models.BooleanField(
        "permitir comentario / observaciones",
        default=True,
        help_text="Añade un campo opcional para alergias, intolerancias o notas del socio.",
    )
    etiqueta_comentario = models.CharField(
        "etiqueta del comentario",
        max_length=140,
        blank=True,
        default="Observaciones, alergias o comentarios (opcional)",
    )
    mostrar_resultados = models.BooleanField(
        "mostrar resultados parciales a socios",
        default=True,
        help_text="Permite a los socios ver el recuento de votos tras participar.",
    )
    fecha_inicio = models.DateTimeField(
        "fecha de inicio",
        null=True,
        blank=True,
        help_text="Opcional. Si se deja vacío estará disponible de inmediato.",
    )
    fecha_fin = models.DateTimeField(
        "fecha límite de votación",
        null=True,
        blank=True,
        help_text="Opcional. Al llegar esta fecha la encuesta deja de admitir votos.",
    )
    activa = models.BooleanField(
        "activa",
        default=True,
        help_text="Solo las encuestas activas y dentro de plazo aparecen en la web para los socios.",
    )
    creada_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="encuestas_creadas",
        verbose_name="creada por",
    )
    creada_en = models.DateTimeField("creada el", auto_now_add=True)
    actualizada_en = models.DateTimeField("actualizada el", auto_now=True)

    objects = EncuestaQuerySet.as_manager()

    class Meta:
        ordering = ("-creada_en",)
        verbose_name = "encuesta"
        verbose_name_plural = "encuestas"

    def __str__(self):
        return self.titulo

    @property
    def esta_vigente(self):
        if not self.activa:
            return False
        ahora = timezone.now()
        if self.fecha_inicio and self.fecha_inicio > ahora:
            return False
        if self.fecha_fin and self.fecha_fin < ahora:
            return False
        return True

    @property
    def estado_clave(self):
        if not self.activa:
            return "inactiva"
        ahora = timezone.now()
        if self.fecha_inicio and self.fecha_inicio > ahora:
            return "programada"
        if self.fecha_fin and self.fecha_fin < ahora:
            return "finalizada"
        return "activa"

    @property
    def estado_etiqueta(self):
        etiquetas = {
            "activa": "Activa",
            "programada": "Programada",
            "finalizada": "Finalizada",
            "inactiva": "Inactiva",
        }
        return etiquetas[self.estado_clave]

    @property
    def titulo_pdf_visible(self):
        return self.nombre_pdf.strip() or "Ver documento informativo (PDF)"


class OpcionEncuesta(models.Model):
    """Opción seleccionable dentro de una encuesta."""

    encuesta = models.ForeignKey(
        Encuesta,
        on_delete=models.CASCADE,
        related_name="opciones",
        verbose_name="encuesta",
    )
    texto = models.CharField("opción", max_length=200)
    descripcion = models.CharField(
        "detalle opcional",
        max_length=260,
        blank=True,
        help_text="Ej.: precio, platos incluidos, horario...",
    )
    orden = models.PositiveSmallIntegerField("orden", default=0)

    class Meta:
        ordering = ("orden", "pk")
        verbose_name = "opción de encuesta"
        verbose_name_plural = "opciones de encuesta"

    def __str__(self):
        return self.texto


class VotoEncuesta(models.Model):
    """Respuesta única de un socio registrado a una encuesta."""

    encuesta = models.ForeignKey(
        Encuesta,
        on_delete=models.CASCADE,
        related_name="votos",
        verbose_name="encuesta",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="votos_encuestas",
        verbose_name="socio",
    )
    opciones = models.ManyToManyField(
        OpcionEncuesta,
        related_name="votos",
        verbose_name="opciones seleccionadas",
    )
    comentario = models.TextField("comentario", max_length=500, blank=True)
    creado_en = models.DateTimeField("votado el", auto_now_add=True)
    actualizado_en = models.DateTimeField("actualizado el", auto_now=True)

    class Meta:
        ordering = ("-actualizado_en",)
        verbose_name = "voto de encuesta"
        verbose_name_plural = "votos de encuestas"
        constraints = [
            models.UniqueConstraint(
                fields=("encuesta", "usuario"),
                name="unique_voto_encuesta_usuario",
            )
        ]

    def __str__(self):
        return f"{self.usuario} — {self.encuesta}"
