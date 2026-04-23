from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Empleado(models.Model):
    class Cargo(models.TextChoices):
        ADMINISTRADOR = "administrador", "Administrador"
        CAJERO = "cajero", "Cajero"
        MOZO = "mozo", "Mozo"
        COCINERO = "cocinero", "Cocinero"
        BARTENDER = "bartender", "Bartender"
        SUPERVISOR = "supervisor", "Supervisor"
        LIMPIEZA = "limpieza", "Limpieza"
        OTRO = "otro", "Otro"

    cedula = models.CharField("cédula", max_length=20, unique=True)
    nombres = models.CharField("nombres", max_length=120)
    apellidos = models.CharField("apellidos", max_length=120)
    telefono = models.CharField("teléfono", max_length=30, blank=True)
    email = models.EmailField("email", blank=True)
    direccion = models.CharField("dirección", max_length=255, blank=True)
    fecha_ingreso = models.DateField("fecha de ingreso")
    cargo = models.CharField("cargo", max_length=30, choices=Cargo.choices)
    salario = models.DecimalField(
        "salario o precio por hora",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    activo = models.BooleanField("activo", default=True)
    puede_acceder_al_sistema = models.BooleanField(
        "puede acceder al sistema",
        default=False,
    )
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        verbose_name="usuario relacionado",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="empleado",
    )
    fecha_creacion = models.DateTimeField("fecha de creación", auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(
        "fecha de actualización",
        auto_now=True,
    )

    class Meta:
        verbose_name = "empleado"
        verbose_name_plural = "empleados"
        ordering = ["apellidos", "nombres"]
        indexes = [
            models.Index(fields=["cedula"]),
            models.Index(fields=["activo", "cargo"]),
        ]

    def __str__(self):
        return f"{self.nombres} {self.apellidos}".strip()

    @property
    def nombre_completo(self):
        return str(self)
