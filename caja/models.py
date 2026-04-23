from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Caja(models.Model):
    class Estado(models.TextChoices):
        ABIERTA = "abierta", "Abierta"
        CERRADA = "cerrada", "Cerrada"

    fecha = models.DateField("fecha", default=timezone.localdate, unique=True)
    usuario_apertura = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="usuario de apertura",
        on_delete=models.PROTECT,
        related_name="cajas_abiertas",
    )
    usuario_cierre = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="usuario de cierre",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="cajas_cerradas",
    )
    monto_inicial = models.DecimalField(
        "monto inicial",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    monto_final = models.DecimalField(
        "monto final",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        null=True,
        blank=True,
    )
    total_ingresos = models.DecimalField(
        "total ingresos",
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    total_egresos = models.DecimalField(
        "total egresos",
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    estado = models.CharField(
        "estado",
        max_length=20,
        choices=Estado.choices,
        default=Estado.ABIERTA,
    )
    observaciones = models.TextField("observaciones", blank=True)
    fecha_apertura = models.DateTimeField("fecha de apertura", default=timezone.now)
    fecha_cierre = models.DateTimeField("fecha de cierre", null=True, blank=True)
    fecha_actualizacion = models.DateTimeField(
        "fecha de actualización",
        auto_now=True,
    )

    class Meta:
        verbose_name = "caja"
        verbose_name_plural = "cajas"
        ordering = ["-fecha"]
        indexes = [
            models.Index(fields=["estado", "fecha"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["estado"],
                condition=models.Q(estado="abierta"),
                name="caja_abierta_unica",
            ),
        ]

    def __str__(self):
        return f"Caja {self.fecha:%d/%m/%Y}"

    @property
    def saldo_teorico(self):
        return self.monto_inicial + self.total_ingresos - self.total_egresos

    @property
    def diferencia_cierre(self):
        if self.monto_final is None:
            return None
        return self.monto_final - self.saldo_teorico

    @property
    def esta_abierta(self):
        return self.estado == self.Estado.ABIERTA


class MovimientoCaja(models.Model):
    class Tipo(models.TextChoices):
        INGRESO = "ingreso", "Ingreso"
        EGRESO = "egreso", "Egreso"

    class MedioPago(models.TextChoices):
        EFECTIVO = "efectivo", "Efectivo"
        DEBITO = "debito", "Débito"
        CREDITO = "credito", "Crédito"
        TRANSFERENCIA = "transferencia", "Transferencia"
        MERCADO_PAGO = "mercado_pago", "Mercado Pago"
        OTRO = "otro", "Otro"

    caja = models.ForeignKey(
        Caja,
        verbose_name="caja",
        on_delete=models.CASCADE,
        related_name="movimientos",
    )
    tipo = models.CharField("tipo", max_length=20, choices=Tipo.choices)
    medio_pago = models.CharField(
        "medio de pago",
        max_length=30,
        choices=MedioPago.choices,
        default=MedioPago.EFECTIVO,
    )
    concepto = models.CharField("concepto", max_length=180)
    monto = models.DecimalField(
        "monto",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    fecha_hora = models.DateTimeField("fecha y hora", default=timezone.now)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="usuario",
        on_delete=models.PROTECT,
        related_name="movimientos_caja",
    )
    comanda = models.OneToOneField(
        "comandas.Comanda",
        verbose_name="comanda relacionada",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="movimiento_caja",
    )
    observaciones = models.TextField("observaciones", blank=True)

    class Meta:
        verbose_name = "movimiento de caja"
        verbose_name_plural = "movimientos de caja"
        ordering = ["-fecha_hora"]
        indexes = [
            models.Index(fields=["tipo", "fecha_hora"]),
            models.Index(fields=["medio_pago", "fecha_hora"]),
        ]

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.concepto} - {self.monto}"
