"""Datos de ejemplo para desarrollar y demostrar el club.

Idempotente: se puede ejecutar varias veces sin duplicar registros.
Crea la configuración del club, lugares de práctica, una quedada
próxima con galería demo y el usuario administrativo.
"""

import shutil
from datetime import date, timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import Configuracion, Lugar
from quedadas.models import MediaQuedada, Quedada

ADMIN_EMAIL = "admin@danceinlinealicante.es"
ADMIN_PASSWORD = "Saloon1920!"

DEMO_MEDIA = [
    ("imagen", "static/img/donde-estamos.webp", "Practicando en la explanada"),
    ("imagen", "static/img/hero.webp", "Encendiendo el baile"),
    ("imagen", "static/img/footer.webp", "Despedida al atardecer"),
]


class Command(BaseCommand):
    help = "Siembra datos de ejemplo del club (idempotente)."

    def handle(self, *args, **options):
        with transaction.atomic():
            self.configuracion()
            self.admin()
            lugares = self.lugares()
            quedada = self.quedada(lugares)
            self.galeria(quedada)
        self.stdout.write(self.style.SUCCESS("Datos de ejemplo listos."))

    # ------------------------------------------------------------------
    def configuracion(self):
        config, creada = Configuracion.objects.get_or_create(pk=1)
        if creada:
            self.stdout.write(f"  ✓ Configuración: {config.nombre_club}")
        else:
            self.stdout.write("  · Configuración ya existía")

    def admin(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        if not User.objects.filter(email=ADMIN_EMAIL).exists():
            User.objects.create_superuser(ADMIN_EMAIL, ADMIN_PASSWORD, nombre="Administrador")
            self.stdout.write(f"  ✓ Admin: {ADMIN_EMAIL} / {ADMIN_PASSWORD} (cámbiala)")
        else:
            self.stdout.write("  · Admin ya existía")

    def lugares(self):
        datos = [
            {
                "nombre": "Salón de Baile El Fogón",
                "descripcion": (
                    "Nuestro cuartel general: suelo de madera, barra de madera y espíritu de saloon. "
                    "Aquí aprendemos los pasos de base y los bailes más clásicos del country."
                ),
                "direccion": "Calle del Alacant, 12, 03008 Alicante",
                "ciudad": "Alicante",
                "horario": "Lunes y jueves, de 18:30 a 20:00",
                "mapa_url": "https://maps.google.com/?q=Calle+del+Alacant+12+Alicante",
                "orden": 1,
            },
            {
                "nombre": "Explanada del Puerto",
                "descripcion": (
                    "Clases al aire libre junto al mar: soleadas de día, frescas de noche. "
                    "Punto de encuentro para principiantes y quedadas abiertas."
                ),
                "direccion": "Explanada de España, 03002 Alicante",
                "ciudad": "Alicante",
                "horario": "Sábados por la mañana (quedadas abiertas)",
                "mapa_url": "https://maps.google.com/?q=Explanada+de+España+Alicante",
                "orden": 2,
            },
        ]
        creados = []
        for dato in datos:
            lugar, _ = Lugar.objects.update_or_create(
                nombre=dato["nombre"], defaults=dato
            )
            creados.append(lugar)
        self.stdout.write(f"  ✓ {len(creados)} lugares de práctica")
        return creados

    def quedada(self, lugares):
        fecha = date.today() + timedelta(days=((5 - date.today().weekday()) % 7 or 7))
        quedada, creada = Quedada.objects.update_or_create(
            titulo="Quedada mensual: noche de country en la Explanada",
            defaults={
                "fecha": fecha,
                "hora": "19:30",
                "lugar": lugares[1].nombre if lugares else "Explanada del Puerto",
                "direccion": lugares[1].direccion if lugares else "",
                "mapa_url": lugares[1].mapa_url if lugares else "",
                "info_adicional": (
                    "Bailaremos «Watermelon Crawl» y «Boot Scootin' Boogie». "
                    "Trae botas cómodas y sombrero: hay barra y refrigerios. "
                    "Los principiantes tienen mini-clase exprés de 15 minutos antes de empezar."
                ),
                "destacada": True,
                "publicado": True,
            },
        )
        self.stdout.write(f"  ✓ Quedada próxima: {quedada.fecha:%d/%m/%Y} {quedada.hora}")
        return quedada

    def galeria(self, quedada):
        base = Path(settings.BASE_DIR)
        destino_dir = Path(settings.MEDIA_ROOT) / "quedadas"
        destino_dir.mkdir(parents=True, exist_ok=True)
        for tipo, ruta, titulo in DEMO_MEDIA:
            destino = destino_dir / Path(ruta).name
            if not destino.exists():
                shutil.copyfile(base / ruta, destino)
            MediaQuedada.objects.get_or_create(
                quedada=quedada,
                titulo=titulo,
                defaults={"tipo": tipo, "archivo": f"quedadas/{destino.name}", "orden": 0},
            )
        self.stdout.write(f"  ✓ Galería demo: {len(DEMO_MEDIA)} medias")
