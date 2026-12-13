from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Configuracion

User = get_user_model()


class LandingAndAuthTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="bailarin@example.com",
            password="PasswordSegura123!",
            nombre="Kike",
        )

    def test_landing_anonimo_muestra_hero_seo_quedadas_y_oculta_galeria(self):
        response = self.client.get(reverse("core:landing"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<h1 id="hero-titulo"')
        self.assertContains(response, "Dance Inline")
        self.assertContains(response, "Alicante")
        self.assertContains(response, 'rel="canonical"')
        self.assertContains(response, "application/ld+json")
        self.assertContains(response, 'id="quedadas"')
        self.assertContains(response, reverse("accounts:login"))
        self.assertNotContains(response, 'id="galeria"')
        self.assertNotContains(response, 'id="galeria-modal"')

    def test_landing_autenticado_muestra_galeria_y_modal(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("core:landing"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="galeria"')
        self.assertContains(response, 'id="galeria-modal"')
        self.assertContains(response, reverse("accounts:logout"))

    def test_pagina_login_dedicada(self):
        url_login = reverse("accounts:login")
        response = self.client.get(url_login)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<h1 id="login-heading"')
        self.assertContains(response, "noindex, nofollow")

        post_resp = self.client.post(
            url_login,
            {"username": "bailarin@example.com", "password": "PasswordSegura123!"},
        )
        self.assertRedirects(post_resp, "/")
        self.assertTrue(int(self.client.session["_auth_user_id"]) == self.user.pk)


class LegalAndCookiesTests(TestCase):
    def test_paginas_legales_devuelven_200_noindex_y_placeholders_por_defecto(self):
        rutas = [
            (reverse("core:aviso_legal"), "Aviso Legal"),
            (reverse("core:politica_privacidad"), "Política de Privacidad"),
            (reverse("core:politica_cookies"), "Política de Cookies"),
        ]
        for url, titulo in rutas:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, msg=url)
            self.assertContains(response, titulo)
            self.assertContains(response, "noindex, follow")
            self.assertContains(response, "data-cookie-banner")
            self.assertContains(response, 'id="cookie-settings-dialog"')

        resp_aviso = self.client.get(reverse("core:aviso_legal"))
        self.assertContains(resp_aviso, "[Pendiente de completar en Administración: NIF/CIF]")
        self.assertContains(resp_aviso, "[Pendiente de completar en Administración: Dirección postal, Alicante]")

    def test_paginas_legales_muestran_datos_de_configuracion_guardados(self):
        Configuracion.objects.create(
            nombre_club="Dance Inline Alicante",
            email="legal@danceinlinealicante.es",
            titular_legal="Asociación Cultural Dance Inline Alicante",
            nif_cif="G12345678",
            domicilio_legal="Explanada de España 10, 03002 Alicante",
            registro_asociacion="Registro de Asociaciones CV n.º 9999",
            dominio_web="danceinlinealicante.es",
            fecha_actualizacion_legal=date(2026, 12, 10),
        )

        resp_aviso = self.client.get(reverse("core:aviso_legal"))
        self.assertEqual(resp_aviso.status_code, 200)
        self.assertContains(resp_aviso, "Asociación Cultural Dance Inline Alicante")
        self.assertContains(resp_aviso, "G12345678")
        self.assertContains(resp_aviso, "Explanada de España 10, 03002 Alicante")
        self.assertContains(resp_aviso, "Registro de Asociaciones CV n.º 9999")
        self.assertContains(resp_aviso, "danceinlinealicante.es")
        self.assertNotContains(resp_aviso, "[Pendiente de completar")

        resp_priv = self.client.get(reverse("core:politica_privacidad"))
        self.assertContains(resp_priv, "Asociación Cultural Dance Inline Alicante")
        self.assertContains(resp_priv, "G12345678")
        self.assertContains(resp_priv, "www.aepd.es")

    def test_landing_cumple_aepd_banner_modal_enlaces_y_mapa_bloqueado(self):
        response = self.client.get(reverse("core:landing"))
        self.assertEqual(response.status_code, 200)

        # Banner de 1.ª capa con igual prominencia + modal 2.ª capa
        self.assertContains(response, "data-cookie-banner")
        self.assertContains(response, "data-cookie-accept-all")
        self.assertContains(response, "data-cookie-reject-all")
        self.assertContains(response, "data-cookie-open-settings")
        self.assertContains(response, 'id="cookie-settings-dialog"')

        # Enlaces legales visibles en el footer
        self.assertContains(response, reverse("core:aviso_legal"))
        self.assertContains(response, reverse("core:politica_privacidad"))
        self.assertContains(response, reverse("core:politica_cookies"))

        # Google Maps bloqueado hasta consentimiento (sin <iframe> directo a maps.google.com)
        self.assertContains(response, 'data-cookie-embed="externos"')
        self.assertContains(response, 'data-cookie-accept-category="externos"')
        self.assertNotContains(response, "<iframe")

