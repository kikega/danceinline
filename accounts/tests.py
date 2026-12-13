from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class RegisterPrivacyTests(TestCase):
    def test_registro_muestra_casilla_privacidad_y_primera_capa_rgpd(self):
        response = self.client.get(reverse("accounts:register"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="aceptar_privacidad"')
        self.assertContains(response, reverse("core:politica_privacidad"))
        self.assertContains(response, reverse("core:aviso_legal"))
        self.assertContains(response, "Información básica sobre protección de datos")

    def test_registro_rechaza_si_no_acepta_privacidad(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "email": "nuevo@example.com",
                "nombre": "Marta",
                "password1": "PasswordSegura123!",
                "password2": "PasswordSegura123!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email="nuevo@example.com").exists())
        self.assertContains(
            response,
            "Debes leer y aceptar la Política de Privacidad y el Aviso Legal para crear tu cuenta.",
        )

    def test_registro_crea_usuario_al_aceptar_privacidad(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "email": "nuevo@example.com",
                "nombre": "Marta",
                "password1": "PasswordSegura123!",
                "password2": "PasswordSegura123!",
                "aceptar_privacidad": "on",
            },
        )
        self.assertRedirects(response, "/")
        user = User.objects.get(email="nuevo@example.com")
        self.assertEqual(user.nombre, "Marta")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
