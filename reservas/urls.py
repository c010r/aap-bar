from django.urls import path

from . import views


app_name = "reservas"

urlpatterns = [
    path("", views.lista_reservas, name="lista"),
    path("nueva/", views.crear_reserva, name="crear"),
    path("<int:pk>/", views.detalle_reserva, name="detalle"),
    path("<int:pk>/editar/", views.editar_reserva, name="editar"),
    path("<int:pk>/estado/<str:estado>/", views.cambiar_estado_reserva, name="cambiar_estado"),
]
