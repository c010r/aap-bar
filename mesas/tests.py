from django.test import TestCase
from django.urls import reverse

from usuarios.models import Usuario

from .models import Mesa


class MesaViewsTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            email="mesas.tests@example.com",
            password="Prueba12345",
            nombres="Mesas",
            rol=Usuario.Rol.MOZO,
        )
        self.mesa = Mesa.objects.create(
            nombre="Vista 1",
            capacidad=4,
            sector="Salon",
            estado=Mesa.Estado.LIBRE,
        )

    def test_cambiar_estado_ignora_siguiente_externo(self):
        self.client.force_login(self.usuario)

        respuesta = self.client.post(
            reverse("mesas:cambiar_estado", args=[self.mesa.pk]),
            {
                "estado": Mesa.Estado.OCUPADA,
                "siguiente": "https://example.com/fuera",
            },
            HTTP_HOST="localhost",
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(
            respuesta["Location"],
            reverse("mesas:detalle", args=[self.mesa.pk]),
        )
