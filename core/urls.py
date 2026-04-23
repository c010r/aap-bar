from django.urls import path

from . import views


app_name = "core"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("configuracion/", views.configuracion_negocio, name="configuracion"),
    path("configuracion/menu/qr/", views.qr_menu_publico, name="qr_menu"),
]
