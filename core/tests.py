from datetime import datetime, time
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from caja.models import Caja, MovimientoCaja
from comandas.models import Comanda
from core.models import ConfiguracionNegocio
from mesas.models import Mesa
from reservas.models import Reserva
from usuarios.models import Usuario


class DashboardTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            email="dashboard@example.com",
            password="Prueba12345",
            nombres="Operador",
            apellidos="Dashboard",
            rol=Usuario.Rol.SUPERVISOR,
        )
        self.hoy = timezone.localdate()
        self.mesa = Mesa.objects.create(
            nombre="1",
            capacidad=4,
            sector="Salon",
            estado=Mesa.Estado.OCUPADA,
        )
        self.caja = Caja.objects.create(
            fecha=self.hoy,
            usuario_apertura=self.usuario,
            monto_inicial=Decimal("1000.00"),
            total_ingresos=Decimal("300.00"),
            total_egresos=Decimal("25.00"),
        )
        MovimientoCaja.objects.create(
            caja=self.caja,
            tipo=MovimientoCaja.Tipo.INGRESO,
            concepto="Venta barra",
            monto=Decimal("300.00"),
            fecha_hora=timezone.make_aware(datetime.combine(self.hoy, time(20, 15))),
            usuario=self.usuario,
        )
        self.comanda = Comanda.objects.create(
            mesa=self.mesa,
            usuario=self.usuario,
            estado=Comanda.Estado.ABIERTA,
        )
        self.reserva = Reserva.objects.create(
            nombre_cliente="Cliente Reserva",
            telefono="099123456",
            fecha=self.hoy,
            hora=time(21, 0),
            cantidad_personas=3,
            mesa=self.mesa,
            estado=Reserva.Estado.CONFIRMADA,
        )
        ConfiguracionNegocio.obtener()

    def test_dashboard_requiere_autenticacion(self):
        respuesta = self.client.get(reverse("core:dashboard"), HTTP_HOST="localhost")

        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("usuarios:login"), respuesta["Location"])

    def test_dashboard_muestra_indicadores_operativos(self):
        self.client.force_login(self.usuario)

        respuesta = self.client.get(reverse("core:dashboard"), HTTP_HOST="localhost")

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ventas de hoy")
        self.assertContains(respuesta, "$ 300")
        self.assertContains(respuesta, "Comandas abiertas")
        self.assertContains(respuesta, "#1")
        self.assertContains(respuesta, "Cliente Reserva")
        self.assertContains(respuesta, "Venta barra")
        self.assertEqual(respuesta.context["caja_hoy"], self.caja)
        self.assertEqual(list(respuesta.context["comandas_abiertas"]), [self.comanda])
        self.assertEqual(list(respuesta.context["reservas_proximas"]), [self.reserva])
