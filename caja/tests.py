from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from usuarios.models import Usuario

from .models import Caja
from .services import abrir_caja


class CajaServicesTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            email="caja.tests@example.com",
            password="Prueba12345",
            nombres="Caja",
            rol=Usuario.Rol.CAJERO,
        )

    def test_no_permite_dos_cajas_abiertas(self):
        abrir_caja(
            usuario=self.usuario,
            fecha=timezone.localdate(),
            monto_inicial=Decimal("1000.00"),
        )

        with self.assertRaisesMessage(ValidationError, "Ya existe una caja abierta."):
            abrir_caja(
                usuario=self.usuario,
                fecha=timezone.localdate() + timedelta(days=1),
                monto_inicial=Decimal("500.00"),
            )

        self.assertEqual(Caja.objects.filter(estado=Caja.Estado.ABIERTA).count(), 1)
