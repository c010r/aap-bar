from django.urls import path

from . import views


app_name = "usuarios"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("perfil/", views.perfil_usuario, name="perfil"),
    path("perfil/password/", views.cambiar_password_propio, name="password_propio"),
    path("usuarios/", views.lista_usuarios, name="lista"),
    path("usuarios/nuevo/", views.crear_usuario, name="crear"),
    path("usuarios/<int:pk>/", views.detalle_usuario, name="detalle"),
    path("usuarios/<int:pk>/editar/", views.editar_usuario, name="editar"),
    path(
        "usuarios/<int:pk>/password/",
        views.cambiar_password_usuario,
        name="cambiar_password",
    ),
    path(
        "usuarios/<int:pk>/estado/",
        views.cambiar_estado_usuario,
        name="cambiar_estado",
    ),
]
