from django.urls import path

from . import views


app_name = "mesas"

urlpatterns = [
    path("", views.lista_mesas, name="lista"),
    path("nueva/", views.crear_mesa, name="crear"),
    path("<int:pk>/", views.detalle_mesa, name="detalle"),
    path("<int:pk>/qr-menu/", views.qr_menu_mesa, name="qr_menu"),
    path("<int:pk>/editar/", views.editar_mesa, name="editar"),
    path("<int:pk>/estado/", views.cambiar_estado_mesa, name="cambiar_estado"),
    path("<int:pk>/desactivar/", views.desactivar_mesa, name="desactivar"),
    path("<int:pk>/activar/", views.activar_mesa, name="activar"),
]
