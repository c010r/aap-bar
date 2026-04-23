from datetime import timedelta, time

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from mesas.models import Mesa
from usuarios.models import Usuario

from .forms import FormularioReserva
from .models import Reserva


class ReservaTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            email="reservas.tests@example.com",
            password="Prueba12345",
            nombres="Reservas",
            rol=Usuario.Rol.CAJERO,
        )
        self.mesa = Mesa.objects.create(
            nombre="Reserva 1",
            capacidad=4,
            sector="Salon",
            estado=Mesa.Estado.LIBRE,
        )
        self.ayer = timezone.localdate() - timedelta(days=1)
        self.manana = timezone.localdate() + timedelta(days=1)

    def _datos_reserva(self, **overrides):
        datos = {
            "nombre_cliente": "Cliente Reserva",
            "telefono": "099123456",
            "fecha": self.manana,
            "hora": time(21, 0),
            "cantidad_personas": 2,
            "mesa": self.mesa.pk,
            "observaciones": "",
            "estado": Reserva.Estado.PENDIENTE,
        }
        datos.update(overrides)
        return datos

    def test_no_permite_crear_reserva_pasada(self):
        formulario = FormularioReserva(data=self._datos_reserva(fecha=self.ayer))

        self.assertFalse(formulario.is_valid())
        self.assertIn(
            "La fecha de la reserva no puede ser pasada.",
            formulario.errors["__all__"],
        )

    def test_permite_editar_reserva_pasada_sin_cambiar_fecha(self):
        reserva = Reserva.objects.create(
            nombre_cliente="Cliente Viejo",
            telefono="099123456",
            fecha=self.ayer,
            hora=time(21, 0),
            cantidad_personas=2,
            mesa=self.mesa,
            estado=Reserva.Estado.CONFIRMADA,
        )
        formulario = FormularioReserva(
            data=self._datos_reserva(
                nombre_cliente="Cliente Actualizado",
                fecha=self.ayer,
                hora=time(21, 0),
                estado=Reserva.Estado.ASISTIO,
            ),
            instance=reserva,
        )

        self.assertTrue(formulario.is_valid(), formulario.errors.as_text())

    def test_no_permite_mover_reserva_a_fecha_pasada(self):
        reserva = Reserva.objects.create(
            nombre_cliente="Cliente Futuro",
            telefono="099123456",
            fecha=self.manana,
            hora=time(21, 0),
            cantidad_personas=2,
            mesa=self.mesa,
            estado=Reserva.Estado.CONFIRMADA,
        )
        formulario = FormularioReserva(
            data=self._datos_reserva(fecha=self.ayer),
            instance=reserva,
        )

        self.assertFalse(formulario.is_valid())
        self.assertIn(
            "La fecha de la reserva no puede ser pasada.",
            formulario.errors["__all__"],
        )

    def test_cambiar_estado_ignora_siguiente_externo(self):
        reserva = Reserva.objects.create(
            nombre_cliente="Cliente",
            telefono="099123456",
            fecha=self.manana,
            hora=time(21, 0),
            cantidad_personas=2,
            mesa=self.mesa,
            estado=Reserva.Estado.PENDIENTE,
        )
        self.client.force_login(self.usuario)

        respuesta = self.client.post(
            reverse(
                "reservas:cambiar_estado",
                args=[reserva.pk, Reserva.Estado.CONFIRMADA],
            ),
            {"siguiente": "https://example.com/fuera"},
            HTTP_HOST="localhost",
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(
            respuesta["Location"],
            reverse("reservas:detalle", args=[reserva.pk]),
        )
