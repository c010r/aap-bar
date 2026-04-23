from datetime import datetime
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from caja.models import Caja, MovimientoCaja
from usuarios.models import Usuario


class ReportesTests(TestCase):
    def setUp(self):
        self.administrador = Usuario.objects.create_user(
            email="admin.reportes@example.com",
            password="Prueba12345",
            nombres="Admin",
            apellidos="Reportes",
            rol=Usuario.Rol.ADMINISTRADOR,
        )
        self.mozo = Usuario.objects.create_user(
            email="mozo.reportes@example.com",
            password="Prueba12345",
            nombres="Mozo",
            apellidos="Reportes",
            rol=Usuario.Rol.MOZO,
        )
        self.fecha = timezone.datetime(2026, 4, 20).date()
        self.fecha_hora = timezone.make_aware(datetime(2026, 4, 20, 15, 30))
        self.caja = Caja.objects.create(
            fecha=self.fecha,
            usuario_apertura=self.administrador,
            monto_inicial=Decimal("1000.00"),
            total_ingresos=Decimal("250.00"),
            total_egresos=Decimal("50.00"),
        )
        MovimientoCaja.objects.create(
            caja=self.caja,
            tipo=MovimientoCaja.Tipo.INGRESO,
            medio_pago=MovimientoCaja.MedioPago.EFECTIVO,
            concepto="Venta mostrador",
            monto=Decimal("250.00"),
            fecha_hora=self.fecha_hora,
            usuario=self.administrador,
        )
        MovimientoCaja.objects.create(
            caja=self.caja,
            tipo=MovimientoCaja.Tipo.EGRESO,
            medio_pago=MovimientoCaja.MedioPago.EFECTIVO,
            concepto="Compra insumos",
            monto=Decimal("50.00"),
            fecha_hora=self.fecha_hora,
            usuario=self.administrador,
        )

    def test_reportes_requiere_autenticacion(self):
        respuesta = self.client.get(reverse("reportes:inicio"), HTTP_HOST="localhost")

        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("usuarios:login"), respuesta["Location"])

    def test_usuario_sin_rol_permitido_es_redirigido(self):
        self.client.force_login(self.mozo)

        respuesta = self.client.get(reverse("reportes:inicio"), HTTP_HOST="localhost")

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], reverse("core:dashboard"))

    def test_inicio_reportes_muestra_boton_csv_y_totales(self):
        self.client.force_login(self.administrador)

        respuesta = self.client.get(
            reverse("reportes:inicio"),
            {"desde": "2026-04-20", "hasta": "2026-04-20"},
            HTTP_HOST="localhost",
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Exportar CSV")
        self.assertContains(respuesta, "Venta mostrador")
        self.assertContains(respuesta, "Compra insumos")
        self.assertEqual(respuesta.context["total_ingresos"], Decimal("250.00"))
        self.assertEqual(respuesta.context["total_egresos"], Decimal("50.00"))

    def test_exportar_reportes_csv(self):
        self.client.force_login(self.administrador)

        respuesta = self.client.get(
            reverse("reportes:exportar_csv"),
            {"desde": "2026-04-20", "hasta": "2026-04-20"},
            HTTP_HOST="localhost",
        )

        contenido = respuesta.content.decode("utf-8-sig")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "text/csv; charset=utf-8-sig")
        self.assertIn(
            'attachment; filename="reportes_2026-04-20_a_2026-04-20.csv"',
            respuesta["Content-Disposition"],
        )
        self.assertIn("Reporte general,2026-04-20 a 2026-04-20", contenido)
        self.assertIn("Totales por medio de pago", contenido)
        self.assertIn("Venta mostrador", contenido)
        self.assertIn("Compra insumos", contenido)

    def test_filtro_rapido_mes_calcula_rango(self):
        self.client.force_login(self.administrador)
        hoy = timezone.localdate()

        respuesta = self.client.get(
            reverse("reportes:inicio"),
            {"periodo": "mes"},
            HTTP_HOST="localhost",
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["periodo"], "mes")
        self.assertEqual(respuesta.context["fecha_desde"], hoy.replace(day=1).isoformat())
        self.assertEqual(respuesta.context["fecha_hasta"], hoy.isoformat())
        self.assertContains(respuesta, "btn-primary")

    def test_mozo_no_puede_exportar_csv(self):
        self.client.force_login(self.mozo)

        respuesta = self.client.get(
            reverse("reportes:exportar_csv"),
            {"desde": "2026-04-20", "hasta": "2026-04-20"},
            HTTP_HOST="localhost",
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], reverse("core:dashboard"))
