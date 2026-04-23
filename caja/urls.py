from django.urls import path

from . import views


app_name = "caja"

urlpatterns = [
    path("", views.resumen_caja, name="resumen"),
    path("apertura/", views.abrir_caja_view, name="apertura"),
    path("<int:pk>/", views.detalle_caja, name="detalle"),
    path("<int:pk>/imprimir/", views.imprimir_caja, name="imprimir"),
    path("<int:pk>/exportar-csv/", views.exportar_caja_csv, name="exportar_csv"),
    path("<int:pk>/movimiento/", views.registrar_movimiento_view, name="movimiento"),
    path("<int:pk>/cierre/", views.cerrar_caja_view, name="cierre"),
]
