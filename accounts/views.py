from django.contrib import messages
from django.contrib.auth import get_user_model, login as auth_login, logout as auth_logout
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.http import HttpResponseRedirect
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import url_has_allowed_host_and_scheme, urlsafe_base64_decode, urlsafe_base64_encode

from core.models import Configuracion

from .forms import LoginForm, RegisterForm, ResetEmailForm, ResetPasswordForm

User = get_user_model()


def _next_seguro(request):
    """Devuelve la URL de retorno comprobando que es interna."""
    candidato = request.POST.get("next") or request.GET.get("next") or "/"
    if url_has_allowed_host_and_scheme(candidato, allowed_hosts={request.get_host()}):
        return candidato
    return "/"


def login_view(request):
    """Página dedicada de inicio de sesión."""
    if request.user.is_authenticated:
        return redirect(_next_seguro(request))

    next_url = request.POST.get("next") or request.GET.get("next")
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            auth_login(request, form.get_user())
            messages.success(request, "¡Bienvenido de nuevo al salón!")
            return redirect(_next_seguro(request))
    else:
        form = LoginForm()
    return render(
        request,
        "accounts/login.html",
        {"form": form, "next_url": next_url or "", "config": Configuracion.cargar()},
    )


def register_view(request):
    """Página dedicada de registro de nuevo socio."""
    if request.user.is_authenticated:
        return redirect("/")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            auth_login(request, usuario)
            messages.success(
                request, "¡Cuenta creada! Ya tienes acceso a la galería y las secciones privadas."
            )
            return redirect("/")
    else:
        form = RegisterForm()
    return render(
        request,
        "accounts/register.html",
        {"form": form, "config": Configuracion.cargar()},
    )


def reset_view(request):
    """Página dedicada para solicitar el enlace de recuperación de contraseña."""
    if request.method == "POST":
        form = ResetEmailForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            usuarios = User.objects.filter(email__iexact=email, is_active=True)
            for usuario in usuarios:
                enviar_correo_recuperacion(request, usuario)
            # Respuesta idéntica exista o no la cuenta (evita revelar emails)
            messages.success(
                request,
                "Si la cuenta existe, te hemos enviado un correo con el enlace de recuperación.",
            )
            return redirect("accounts:login")
    else:
        form = ResetEmailForm()
    return render(
        request,
        "accounts/reset.html",
        {"form": form, "config": Configuracion.cargar()},
    )


def reset_confirm_view(request, uidb64, token):
    """Página dedicada para definir la nueva contraseña desde el enlace del correo."""
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        usuario = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        usuario = None

    if usuario is None or not default_token_generator.check_token(usuario, token):
        messages.error(
            request, "El enlace de recuperación no es válido o ha caducado."
        )
        return redirect("accounts:login")

    if request.method == "POST":
        form = ResetPasswordForm(request.POST)
        if form.is_valid():
            usuario.set_password(form.cleaned_data["password1"])
            usuario.save()
            messages.success(
                request, "Contraseña actualizada. Ya puedes iniciar sesión."
            )
            return redirect("accounts:login")
    else:
        form = ResetPasswordForm()
    return render(
        request,
        "accounts/reset_confirm.html",
        {
            "form": form,
            "uidb64": uidb64,
            "token": token,
            "config": Configuracion.cargar(),
        },
    )


def logout_view(request):
    auth_logout(request)
    messages.info(request, "Hasta la próxima, dancer.")
    return HttpResponseRedirect("/")


def enviar_correo_recuperacion(request, usuario):
    """Envía el correo con el enlace de restablecimiento."""
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    enlace = request.build_absolute_uri(reverse("accounts:reset_confirm", args=[uid, token]))
    cuerpo = render_to_string(
        "accounts/email_recuperacion.txt",
        {"usuario": usuario, "enlace": enlace},
    )
    send_mail(
        "Dance Inline Alicante — Recupera tu contraseña",
        cuerpo,
        from_email=None,  # usa DEFAULT_FROM_EMAIL
        recipient_list=[usuario.email],
        fail_silently=False,
    )
