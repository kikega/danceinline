from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class LoginForm(AuthenticationForm):
    """Acceso con email como identificador."""

    username = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(
            attrs={
                "class": "input",
                "placeholder": "tu@correo.es",
                "autocomplete": "username",
                "inputmode": "email",
                "spellcheck": "false",
                "autocapitalize": "none",
                "autocorrect": "off",
                "enterkeyhint": "next",
                "required": True,
            }
        ),
    )
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "input pr-12",
                "placeholder": "••••••••",
                "autocomplete": "current-password",
                "enterkeyhint": "done",
                "required": True,
            }
        ),
    )

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "No encontramos ninguna cuenta con ese correo y contraseña.",
    }


class RegisterForm(UserCreationForm):
    """Registro de nuevo dancer."""

    email = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(
            attrs={
                "class": "input",
                "placeholder": "tu@correo.es",
                "autocomplete": "username",
                "inputmode": "email",
                "spellcheck": "false",
                "autocapitalize": "none",
                "autocorrect": "off",
                "enterkeyhint": "next",
                "required": True,
            }
        ),
    )
    nombre = forms.CharField(
        label="Nombre",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "input",
                "placeholder": "Tu nombre",
                "autocomplete": "name",
                "enterkeyhint": "next",
                "required": True,
            }
        ),
    )
    password1 = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "input pr-12",
                "placeholder": "Mínimo 8 caracteres",
                "autocomplete": "new-password",
                "minlength": "8",
                "enterkeyhint": "next",
                "required": True,
            }
        ),
        help_text="Mínimo 8 caracteres; evita contraseñas demasiado comunes.",
    )
    password2 = forms.CharField(
        label="Repite la contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "input pr-12",
                "placeholder": "Repite la contraseña",
                "autocomplete": "new-password",
                "minlength": "8",
                "enterkeyhint": "done",
                "required": True,
            }
        ),
    )
    aceptar_privacidad = forms.BooleanField(
        label="Acepto la Política de Privacidad y el Aviso Legal",
        required=True,
        error_messages={
            "required": "Debes leer y aceptar la Política de Privacidad y el Aviso Legal para crear tu cuenta.",
        },
        widget=forms.CheckboxInput(
            attrs={
                "class": "mt-0.5 size-5 shrink-0 cursor-pointer accent-brand-600",
                "required": True,
            }
        ),
    )

    class Meta:
        model = User
        fields = ("email", "nombre")

    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con ese correo.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.nombre = self.cleaned_data["nombre"]
        if commit:
            user.save()
        return user


class ResetEmailForm(forms.Form):
    """Solicita el enlace de recuperación por email."""

    email = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(
            attrs={
                "class": "input",
                "placeholder": "tu@correo.es",
                "autocomplete": "email",
                "inputmode": "email",
                "spellcheck": "false",
                "autocapitalize": "none",
                "autocorrect": "off",
                "enterkeyhint": "done",
                "required": True,
            }
        ),
    )


class ResetPasswordForm(forms.Form):
    """Define la nueva contraseña."""

    password1 = forms.CharField(
        label="Nueva contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "input pr-12",
                "autocomplete": "new-password",
                "minlength": "8",
                "enterkeyhint": "next",
                "required": True,
            }
        ),
    )
    password2 = forms.CharField(
        label="Repite la nueva contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "input pr-12",
                "autocomplete": "new-password",
                "minlength": "8",
                "enterkeyhint": "done",
                "required": True,
            }
        ),
    )

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get("password1"), cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Las contraseñas no coinciden.")
        if p1:
            from django.contrib.auth.password_validation import validate_password

            validate_password(p1)
        return cleaned
