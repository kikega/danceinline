from django.urls import path

from . import views

app_name = "encuestas"

urlpatterns = [
    # Acciones de socios registrados
    path("<int:pk>/votar/", views.votar_view, name="votar"),
    path("<int:pk>/pdf/", views.descargar_pdf_view, name="descargar_pdf"),
    # Panel de gestión (solo administradores)
    path("gestion/", views.panel_lista_view, name="panel_lista"),
    path("gestion/nueva/", views.panel_crear_view, name="panel_crear"),
    path("gestion/<int:pk>/editar/", views.panel_editar_view, name="panel_editar"),
    path(
        "gestion/<int:pk>/resultados/",
        views.panel_resultados_view,
        name="panel_resultados",
    ),
    path(
        "gestion/<int:pk>/exportar-csv/",
        views.panel_exportar_csv_view,
        name="panel_exportar_csv",
    ),
    path(
        "gestion/<int:pk>/estado/",
        views.panel_toggle_activa_view,
        name="panel_toggle_activa",
    ),
    path(
        "gestion/<int:pk>/eliminar/",
        views.panel_eliminar_view,
        name="panel_eliminar",
    ),
]
