from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("entrar/", views.login_view, name="login"),
    path("salir/", views.logout_view, name="logout"),
    path("registro/", views.register_view, name="register"),
    path("recuperar/", views.reset_view, name="reset"),
    path(
        "recuperar/<str:uidb64>/<str:token>/",
        views.reset_confirm_view,
        name="reset_confirm",
    ),
]
