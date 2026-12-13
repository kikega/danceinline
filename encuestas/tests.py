import tempfile
from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from quedadas.models import Quedada

from .models import Encuesta, OpcionEncuesta, VotoEncuesta
from .validators import MAX_PDF_SIZE_BYTES, validar_archivo_pdf

User = get_user_model()

VALID_PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class EncuestasTests(TestCase):
    def setUp(self):
        self.socio = User.objects.create_user(
            email="socio@example.com",
            password="PasswordSegura123!",
            nombre="Laura",
            apellidos="Gómez",
        )
        self.admin = User.objects.create_superuser(
            email="admin@example.com",
            password="AdminPassword123!",
            nombre="Kike",
        )
        self.quedada = Quedada.objects.create(
            titulo="Quedada de Verano en la Playa",
            fecha=date.today() + timedelta(days=10),
            hora=time(19, 30),
            lugar="Paseo de Gomiz",
            publicado=True,
        )

    def _crear_encuesta(self, **kwargs):
        defaults = {
            "titulo": "Elección de menú cena del club",
            "descripcion": "Elige tu menú preferido para el sábado.",
            "categoria": Encuesta.Categoria.MENU,
            "tipo_seleccion": Encuesta.TipoSeleccion.UNICA,
            "activa": True,
            "creada_por": self.admin,
        }
        defaults.update(kwargs)
        encuesta = Encuesta.objects.create(**defaults)
        op1 = OpcionEncuesta.objects.create(
            encuesta=encuesta, texto="Menú 1 — Paella", orden=1
        )
        op2 = OpcionEncuesta.objects.create(
            encuesta=encuesta, texto="Menú 2 — Solomillo", orden=2
        )
        return encuesta, op1, op2

    # ------------------------------------------------------------------
    # 1. Modelos y validadores
    # ------------------------------------------------------------------
    def test_validador_pdf_acepta_pdf_valido_y_rechaza_invalidos(self):
        pdf_ok = SimpleUploadedFile(
            "menu.pdf", VALID_PDF_BYTES, content_type="application/pdf"
        )
        validar_archivo_pdf(pdf_ok)

        no_pdf_ext = SimpleUploadedFile(
            "menu.txt", VALID_PDF_BYTES, content_type="text/plain"
        )
        with self.assertRaises(ValidationError):
            validar_archivo_pdf(no_pdf_ext)

        fake_pdf = SimpleUploadedFile(
            "falso.pdf", b"<html><script>alert(1)</script></html>", content_type="application/pdf"
        )
        with self.assertRaises(ValidationError):
            validar_archivo_pdf(fake_pdf)

        big_pdf = SimpleUploadedFile(
            "grande.pdf",
            b"%PDF-1.4\n" + (b"0" * (MAX_PDF_SIZE_BYTES + 1)),
            content_type="application/pdf",
        )
        with self.assertRaises(ValidationError):
            validar_archivo_pdf(big_pdf)

    def test_estados_y_queryset_vigentes(self):
        ahora = timezone.now()
        activa, _, _ = self._crear_encuesta(titulo="Activa")
        inactiva, _, _ = self._crear_encuesta(titulo="Inactiva", activa=False)
        futura, _, _ = self._crear_encuesta(
            titulo="Futura", fecha_inicio=ahora + timedelta(days=2)
        )
        caducada, _, _ = self._crear_encuesta(
            titulo="Caducada", fecha_fin=ahora - timedelta(hours=1)
        )

        self.assertEqual(activa.estado_etiqueta, "Activa")
        self.assertEqual(inactiva.estado_etiqueta, "Inactiva")
        self.assertEqual(futura.estado_etiqueta, "Programada")
        self.assertEqual(caducada.estado_etiqueta, "Finalizada")

        vigentes = list(Encuesta.objects.vigentes())
        self.assertEqual(vigentes, [activa])

    def test_restriccion_voto_unico_por_usuario_y_encuesta(self):
        encuesta, _, _ = self._crear_encuesta()
        VotoEncuesta.objects.create(encuesta=encuesta, usuario=self.socio)
        with self.assertRaises(IntegrityError):
            VotoEncuesta.objects.create(encuesta=encuesta, usuario=self.socio)

    # ------------------------------------------------------------------
    # 2. Visibilidad en la landing y popup en quedadas
    # ------------------------------------------------------------------
    def test_landing_anonimo_nunca_ve_encuestas_ni_popup_quedada(self):
        encuesta, _, _ = self._crear_encuesta(quedada=self.quedada)
        response = self.client.get(reverse("core:landing"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="encuestas"')
        self.assertNotContains(response, f'id="encuesta-dialog-{encuesta.pk}"')
        self.assertNotContains(response, encuesta.titulo)
        self.assertNotContains(response, reverse("encuestas:panel_lista"))

    def test_landing_socio_oculta_seccion_si_no_hay_encuestas_activas(self):
        self._crear_encuesta(activa=False)
        self.client.force_login(self.socio)
        response = self.client.get(reverse("core:landing"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="encuestas"')
        self.assertNotContains(response, "#encuestas")
        self.assertNotContains(response, reverse("encuestas:panel_lista"))

    def test_landing_socio_muestra_encuestas_modal_y_popup_en_quedada(self):
        encuesta, _, _ = self._crear_encuesta(quedada=self.quedada)
        self.client.force_login(self.socio)
        response = self.client.get(reverse("core:landing"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="encuestas"')
        self.assertContains(response, f'id="encuesta-dialog-{encuesta.pk}"')
        self.assertContains(response, f'commandfor="encuesta-dialog-{encuesta.pk}"')
        self.assertContains(response, encuesta.titulo)
        self.assertNotContains(response, reverse("encuestas:panel_lista"))

    def test_landing_admin_ve_acceso_gestion_aunque_no_haya_activas(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("core:landing"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="encuestas"')
        self.assertContains(response, reverse("encuestas:panel_lista"))

    # ------------------------------------------------------------------
    # 3. Votación (POST estándar y AJAX JSON)
    # ------------------------------------------------------------------
    def test_votar_anonimo_redirige_a_login(self):
        encuesta, op1, _ = self._crear_encuesta()
        resp = self.client.post(
            reverse("encuestas:votar", args=[encuesta.pk]),
            {"opciones": [op1.pk]},
        )
        self.assertRedirects(
            resp, f"{reverse('accounts:login')}?next={reverse('encuestas:votar', args=[encuesta.pk])}"
        )

    def test_votar_opcion_unica_actualizar_y_validar_reglas(self):
        encuesta, op1, op2 = self._crear_encuesta()
        otra_encuesta, op_ajena, _ = self._crear_encuesta(titulo="Otra")
        self.client.force_login(self.socio)
        url = reverse("encuestas:votar", args=[encuesta.pk])

        # Rechaza seleccionar 2 opciones en encuesta de selección única
        resp_multi = self.client.post(
            url,
            {"opciones": [op1.pk, op2.pk]},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp_multi.status_code, 400)
        self.assertFalse(resp_multi.json()["ok"])

        # Rechaza opción de otra encuesta
        resp_ajena = self.client.post(
            url,
            {"opciones": [op_ajena.pk]},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp_ajena.status_code, 400)

        # Voto válido vía AJAX
        resp_ok = self.client.post(
            url,
            {"opciones": [op1.pk], "comentario": "Sin gluten por favor"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp_ok.status_code, 200)
        data = resp_ok.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["total_votos"], 1)
        self.assertEqual(data["mi_voto"]["opciones_ids"], [op1.pk])
        self.assertEqual(data["mi_voto"]["comentario"], "Sin gluten por favor")

        # Actualizar voto del mismo usuario
        resp_upd = self.client.post(
            url,
            {"opciones": [op2.pk], "comentario": "Cambio a carne"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp_upd.status_code, 200)
        self.assertEqual(VotoEncuesta.objects.filter(encuesta=encuesta).count(), 1)
        voto = VotoEncuesta.objects.get(encuesta=encuesta, usuario=self.socio)
        self.assertEqual(list(voto.opciones.all()), [op2])

        # Rechaza votar si la encuesta se cierra
        encuesta.activa = False
        encuesta.save(update_fields=["activa"])
        resp_closed = self.client.post(
            url,
            {"opciones": [op1.pk]},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp_closed.status_code, 400)

    def test_votar_seleccion_multiple(self):
        encuesta, op1, op2 = self._crear_encuesta(
            tipo_seleccion=Encuesta.TipoSeleccion.MULTIPLE
        )
        self.client.force_login(self.socio)
        resp = self.client.post(
            reverse("encuestas:votar", args=[encuesta.pk]),
            {"opciones": [op1.pk, op2.pk]},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["mi_voto"]["opciones_ids"], sorted([op1.pk, op2.pk]))

    # ------------------------------------------------------------------
    # 4. Descarga segura de PDF
    # ------------------------------------------------------------------
    def test_descarga_pdf_control_acceso_y_cabeceras(self):
        pdf = SimpleUploadedFile(
            "programa.pdf", VALID_PDF_BYTES, content_type="application/pdf"
        )
        encuesta, _, _ = self._crear_encuesta(archivo_pdf=pdf, nombre_pdf="Programa del viaje")
        url_pdf = reverse("encuestas:descargar_pdf", args=[encuesta.pk])

        # Anónimo redirigido a login
        resp_anon = self.client.get(url_pdf)
        self.assertEqual(resp_anon.status_code, 302)
        self.assertIn(reverse("accounts:login"), resp_anon["Location"])

        # Socio registrado accede al PDF de encuesta activa
        self.client.force_login(self.socio)
        resp_socio = self.client.get(url_pdf)
        self.assertEqual(resp_socio.status_code, 200)
        self.assertEqual(resp_socio["Content-Type"], "application/pdf")
        self.assertEqual(resp_socio["X-Content-Type-Options"], "nosniff")
        resp_socio.close()

        # Si la encuesta se desactiva, socio recibe 404 pero admin sí puede verlo
        encuesta.activa = False
        encuesta.save(update_fields=["activa"])
        self.assertEqual(self.client.get(url_pdf).status_code, 404)

        self.client.force_login(self.admin)
        resp_admin = self.client.get(url_pdf)
        self.assertEqual(resp_admin.status_code, 200)
        resp_admin.close()

    # ------------------------------------------------------------------
    # 5. Panel de administración: permisos, CRUD y exportación CSV
    # ------------------------------------------------------------------
    def test_panel_admin_prohibido_para_socios_no_admin(self):
        encuesta, _, _ = self._crear_encuesta()
        self.client.force_login(self.socio)

        rutas_get = [
            reverse("encuestas:panel_lista"),
            reverse("encuestas:panel_crear"),
            reverse("encuestas:panel_editar", args=[encuesta.pk]),
            reverse("encuestas:panel_resultados", args=[encuesta.pk]),
            reverse("encuestas:panel_exportar_csv", args=[encuesta.pk]),
        ]
        for ruta in rutas_get:
            self.assertEqual(self.client.get(ruta).status_code, 403, msg=ruta)

        rutas_post = [
            reverse("encuestas:panel_toggle_activa", args=[encuesta.pk]),
            reverse("encuestas:panel_eliminar", args=[encuesta.pk]),
        ]
        for ruta in rutas_post:
            self.assertEqual(self.client.post(ruta).status_code, 403, msg=ruta)

    def test_admin_crud_completo_y_csv_seguro(self):
        self.client.force_login(self.admin)

        # Crear encuesta con 2 opciones + PDF
        pdf = SimpleUploadedFile(
            "menu-navidad.pdf", VALID_PDF_BYTES, content_type="application/pdf"
        )
        payload = {
            "titulo": "Viaje Country a Valencia",
            "categoria": Encuesta.Categoria.VIAJE,
            "descripcion": "Vota si vienes en autobús o coche.",
            "quedada": self.quedada.pk,
            "tipo_seleccion": Encuesta.TipoSeleccion.UNICA,
            "archivo_pdf": pdf,
            "nombre_pdf": "Itinerario Valencia",
            "activa": "on",
            "mostrar_resultados": "on",
            "permitir_comentario": "on",
            "etiqueta_comentario": "Notas del viaje",
            "opciones-TOTAL_FORMS": "2",
            "opciones-INITIAL_FORMS": "0",
            "opciones-MIN_NUM_FORMS": "0",
            "opciones-MAX_NUM_FORMS": "1000",
            "opciones-0-texto": "Autobús del club",
            "opciones-0-descripcion": "Salida 09:00",
            "opciones-0-orden": "1",
            "opciones-1-texto": "Coche particular",
            "opciones-1-descripcion": "",
            "opciones-1-orden": "2",
        }
        resp_crear = self.client.post(reverse("encuestas:panel_crear"), payload)
        self.assertRedirects(resp_crear, reverse("encuestas:panel_lista"))
        encuesta = Encuesta.objects.get(titulo="Viaje Country a Valencia")
        self.assertEqual(encuesta.opciones.count(), 2)
        self.assertTrue(bool(encuesta.archivo_pdf))

        # Registrar voto con intento de fórmula CSV en comentario
        op = encuesta.opciones.first()
        voto = VotoEncuesta.objects.create(
            encuesta=encuesta, usuario=self.socio, comentario="=CMD|' /C calc'!A0"
        )
        voto.opciones.add(op)

        # Ver resultados y exportar CSV
        resp_res = self.client.get(reverse("encuestas:panel_resultados", args=[encuesta.pk]))
        self.assertEqual(resp_res.status_code, 200)
        self.assertContains(resp_res, "Laura Gómez")

        resp_csv = self.client.get(reverse("encuestas:panel_exportar_csv", args=[encuesta.pk]))
        self.assertEqual(resp_csv.status_code, 200)
        contenido_csv = resp_csv.content.decode("utf-8-sig")
        self.assertIn("'=CMD|", contenido_csv)

        # Toggle estado
        resp_toggle = self.client.post(
            reverse("encuestas:panel_toggle_activa", args=[encuesta.pk])
        )
        self.assertRedirects(resp_toggle, reverse("encuestas:panel_lista"))
        encuesta.refresh_from_db()
        self.assertFalse(encuesta.activa)

        # Eliminar
        resp_del = self.client.post(
            reverse("encuestas:panel_eliminar", args=[encuesta.pk])
        )
        self.assertRedirects(resp_del, reverse("encuestas:panel_lista"))
        self.assertFalse(Encuesta.objects.filter(pk=encuesta.pk).exists())
