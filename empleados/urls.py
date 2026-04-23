from django.urls import path

from . import views


app_name = "empleados"

urlpatterns = [
    path("", views.lista_empleados, name="lista"),
    path("nuevo/", views.crear_empleado, name="crear"),
    path("<int:pk>/", views.detalle_empleado, name="detalle"),
    path("<int:pk>/editar/", views.editar_empleado, name="editar"),
    path("<int:pk>/desactivar/", views.desactivar_empleado, name="desactivar"),
    path("<int:pk>/activar/", views.activar_empleado, name="activar"),
]
