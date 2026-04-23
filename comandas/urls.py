from django.urls import path

from . import views


app_name = "comandas"

urlpatterns = [
    path("", views.lista_comandas, name="lista"),
    path("abrir/", views.abrir_comanda_view, name="abrir"),
    path("cocina/", views.panel_cocina, name="cocina"),
    path("<int:pk>/", views.detalle_comanda, name="detalle"),
    path("<int:pk>/ticket/", views.ticket_comanda, name="ticket"),
    path("<int:pk>/agregar/", views.agregar_detalle, name="agregar_detalle"),
    path("<int:pk>/cerrar/", views.cerrar_comanda_view, name="cerrar"),
    path("<int:pk>/anular/", views.anular_comanda_view, name="anular"),
    path("items/<int:pk>/estado/", views.cambiar_estado_detalle, name="cambiar_estado_detalle"),
    path("items/<int:pk>/editar/", views.editar_detalle, name="editar_detalle"),
    path("items/<int:pk>/eliminar/", views.eliminar_detalle_view, name="eliminar_detalle"),
]
