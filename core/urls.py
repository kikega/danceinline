from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("aviso-legal/", views.aviso_legal, name="aviso_legal"),
    path("politica-de-privacidad/", views.politica_privacidad, name="politica_privacidad"),
    path("politica-de-cookies/", views.politica_cookies, name="politica_cookies"),
]
