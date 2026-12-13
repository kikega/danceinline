from datetime import date

from django.db import models


class QuedadaQuerySet(models.QuerySet):
    def publicadas(self):
        return self.filter(publicado=True)

    def proximas(self):
        return self.filter(fecha__gte=date.today())

    def pasadas(self):
        return self.filter(fecha__lt=date.today())


class Quedada(models.Model):
    """Quedada para bailar: dónde, cuándo y detalles extra."""

    titulo = models.CharField(
        "título", max_length=160,
        help_text="Ej.: Quedada de primavera en el Paseo de Gomiz.",
    )
    fecha = models.DateField("fecha")
    hora = models.TimeField("hora")
    lugar = models.CharField(
        "lugar", max_length=200,
        help_text="Nombre del local, plaza o paseo donde nos vemos.",
    )
    direccion = models.CharField("dirección", max_length=220, blank=True)
    mapa_url = models.URLField(
        "enlace a mapa", blank=True,
        help_text="Enlace a Google Maps del punto de encuentro.",
    )
    info_adicional = models.TextField(
        "información adicional", blank=True,
        help_text="Detalles libres: tema, nivel, aparición de grupo, etc.",
    )
    destacada = models.BooleanField(
        "destacada", default=False,
        help_text="La quedada destacada se muestra grande en la portada.",
    )
    publicado = models.BooleanField("publicado", default=True)

    objects = QuedadaQuerySet.as_manager()

    class Meta:
        ordering = ("-fecha",)
        verbose_name = "quedada"
        verbose_name_plural = "quedadas"

    def __str__(self):
        return f"{self.titulo} — {self.fecha:%d/%m/%Y} {self.hora:%H:%M}"

    @property
    def es_proxima(self):
        return self.fecha >= date.today()


class MediaQuerySet(models.QuerySet):
    """Solo material publicado de quedadas publicadas (galería de socios)."""

    def activos(self):
        return (
            self.filter(publicado=True, quedada__publicado=True)
            .select_related("quedada")
        )


class MediaQuedada(models.Model):
    """Fotografía o vídeo de una quedada, para la galería de socios."""

    class Tipo(models.TextChoices):
        IMAGEN = "imagen", "Imagen"
        VIDEO = "video", "Vídeo"

    quedada = models.ForeignKey(
        Quedada, on_delete=models.CASCADE, related_name="medias", verbose_name="quedada"
    )
    tipo = models.CharField("tipo", max_length=10, choices=Tipo.choices, default=Tipo.IMAGEN)
    archivo = models.FileField("archivo", upload_to="quedadas/%Y/%m/")
    titulo = models.CharField(
        "título", max_length=140, blank=True,
        help_text="Pie de foto que se verá en la galería.",
    )
    orden = models.PositiveSmallIntegerField("orden", default=0)
    publicado = models.BooleanField("publicado", default=True)

    objects = MediaQuerySet.as_manager()

    class Meta:
        ordering = ("orden", "pk")
        verbose_name = "media de quedada"
        verbose_name_plural = "medias de quedadas"

    def __str__(self):
        return self.titulo or f"{self.get_tipo_display()} de {self.quedada}"
