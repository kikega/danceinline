from django.core.exceptions import ObjectDoesNotExist
from django.db import models


class Lugar(models.Model):
    """Sitio donde practicamos baile inline."""

    nombre = models.CharField("nombre", max_length=120)
    descripcion = models.TextField(
        "descripción", blank=True, help_text="Una o dos frases con el ambiente del sitio."
    )
    direccion = models.CharField("dirección", max_length=220)
    ciudad = models.CharField("ciudad", max_length=120, default="Alicante")
    horario = models.CharField(
        "horario", max_length=140, blank=True,
        help_text="Ej.: Lunes y jueves, de 18:30 a 20:00.",
    )
    imagen = models.ImageField(
        "imagen", blank=True, upload_to="lugares/",
        help_text="Opcional. Si se omite se usa la imagen de la sección.",
    )
    mapa_url = models.URLField(
        "enlace a mapa", blank=True,
        help_text="Enlace a Google Maps o Apple Maps del sitio.",
    )
    orden = models.PositiveSmallIntegerField("orden", default=0)
    activo = models.BooleanField("activo", default=True)

    class Meta:
        ordering = ("orden", "nombre")
        verbose_name = "lugar de práctica"
        verbose_name_plural = "lugares de práctica"

    def __str__(self):
        return self.nombre


class Configuracion(models.Model):
    """Datos de contacto y redes editable desde el panel de administración."""

    nombre_club = models.CharField("nombre del club", max_length=120, default="Dance Inline Alicante")
    email = models.EmailField("email de contacto", default="hola@danceinlinealicante.es")
    telefono = models.CharField("teléfono", max_length=30, blank=True)
    dias_practica = models.CharField(
        "días de práctica", max_length=220, default="Lunes y jueves, de 18:30 a 20:00"
    )
    instagram_url = models.URLField("Instagram", blank=True)
    facebook_url = models.URLField("Facebook", blank=True)
    youtube_url = models.URLField("YouTube", blank=True)
    tiktok_url = models.URLField("TikTok", blank=True)

    # Datos legales (LSSI-CE Art. 10 y RGPD/LOPDGDD Art. 13)
    titular_legal = models.CharField(
        "titular / razón social",
        max_length=200,
        blank=True,
        help_text="Nombre completo o denominación del club/asociación responsable del sitio web (Art. 10 LSSI-CE).",
    )
    nif_cif = models.CharField(
        "NIF / CIF",
        max_length=30,
        blank=True,
        help_text="Número de identificación fiscal del titular (Art. 10 LSSI-CE).",
    )
    domicilio_legal = models.CharField(
        "domicilio social / dirección",
        max_length=260,
        blank=True,
        help_text="Dirección postal a efectos legales y de ejercicio de derechos RGPD.",
    )
    registro_asociacion = models.CharField(
        "datos registrales",
        max_length=220,
        blank=True,
        help_text="Opcional. Ej.: Inscrita en el Registro de Asociaciones de la Comunitat Valenciana con n.º ...",
    )
    dominio_web = models.CharField(
        "dominio web",
        max_length=160,
        blank=True,
        help_text="Opcional. Ej.: danceinlinealicante.es (si se omite se usa el dominio actual).",
    )
    fecha_actualizacion_legal = models.DateField(
        "última actualización legal",
        null=True,
        blank=True,
        help_text="Fecha visible en los textos legales. Si se omite se muestra la fecha de la versión vigente.",
    )

    class Meta:
        verbose_name = "configuración del club"
        verbose_name_plural = "configuración del club"

    def __str__(self):
        return self.nombre_club

    def save(self, *args, **kwargs):
        # Singleton: siempre el registro con pk=1
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def cargar(cls):
        try:
            return cls.objects.get(pk=1)
        except (ObjectDoesNotExist, cls.DoesNotExist):
            return cls()


class Enlace(models.Model):
    """Enlaces rápidos de interés en el footer (opcional)."""

    texto = models.CharField("texto", max_length=120)
    url = models.URLField("url")
    orden = models.PositiveSmallIntegerField("orden", default=0)

    class Meta:
        ordering = ("orden",)
        verbose_name = "enlace de interés"
        verbose_name_plural = "enlaces de interés"

    def __str__(self):
        return self.texto
