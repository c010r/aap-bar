from django.urls import path

from . import views


app_name = "productos"

urlpatterns = [
    path("", views.lista_productos, name="lista"),
    path("nuevo/", views.crear_producto, name="crear"),
    path("<int:pk>/", views.detalle_producto, name="detalle"),
    path("<int:pk>/editar/", views.editar_producto, name="editar"),
    path("<int:pk>/desactivar/", views.desactivar_producto, name="desactivar"),
    path("<int:pk>/activar/", views.activar_producto, name="activar"),
    path("categorias/", views.lista_categorias, name="categorias"),
    path("categorias/nueva/", views.crear_categoria, name="crear_categoria"),
    path("categorias/<int:pk>/editar/", views.editar_categoria, name="editar_categoria"),
    path(
        "categorias/<int:pk>/desactivar/",
        views.desactivar_categoria,
        name="desactivar_categoria",
    ),
    path(
        "categorias/<int:pk>/activar/",
        views.activar_categoria,
        name="activar_categoria",
    ),
]
