from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from mesas.models import Mesa
from productos.models import Producto


class Comanda(models.Model):
    class Estado(models.TextChoices):
        ABIERTA = "abierta", "Abierta"
        CERRADA = "cerrada", "Cerrada"
        ANULADA = "anulada", "Anulada"

    mesa = models.ForeignKey(
        Mesa,
        verbose_name="mesa",
        on_delete=models.PROTECT,
        related_name="comandas",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="mozo",
        on_delete=models.PROTECT,
        related_name="comandas",
    )
    fecha_apertura = models.DateTimeField("fecha de apertura", default=timezone.now)
    fecha_cierre = models.DateTimeField("fecha de cierre", null=True, blank=True)
    estado = models.CharField(
        "estado",
        max_length=20,
        choices=Estado.choices,
        default=Estado.ABIERTA,
    )
    observaciones = models.TextField("observaciones", blank=True)
    fecha_actualizacion = models.DateTimeField(
        "fecha de actualización",
        auto_now=True,
    )

    class Meta:
        verbose_name = "comanda"
        verbose_name_plural = "comandas"
        ordering = ["-fecha_apertura"]
        indexes = [
            models.Index(fields=["estado", "fecha_apertura"]),
            models.Index(fields=["mesa", "estado"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["mesa"],
                condition=models.Q(estado="abierta"),
                name="comanda_abierta_unica_por_mesa",
            ),
        ]

    def __str__(self):
        return f"Comanda #{self.pk} - {self.mesa}"

    @property
    def total(self):
        return sum((detalle.subtotal for detalle in self.detalles.all()), Decimal("0.00"))

    @property
    def cantidad_items(self):
        return sum(detalle.cantidad for detalle in self.detalles.all())

    @property
    def esta_abierta(self):
        return self.estado == self.Estado.ABIERTA


class DetalleComanda(models.Model):
    class EstadoPreparacion(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        PREPARANDO = "preparando", "Preparando"
        LISTO = "listo", "Listo"
        ENTREGADO = "entregado", "Entregado"

    comanda = models.ForeignKey(
        Comanda,
        verbose_name="comanda",
        on_delete=models.CASCADE,
        related_name="detalles",
    )
    producto = models.ForeignKey(
        Producto,
        verbose_name="producto",
        on_delete=models.PROTECT,
        related_name="detalles_comanda",
    )
    cantidad = models.PositiveIntegerField(
        "cantidad",
        validators=[MinValueValidator(1)],
    )
    precio_unitario = models.DecimalField(
        "precio unitario",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    subtotal = models.DecimalField(
        "subtotal",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    observaciones = models.CharField("observaciones", max_length=255, blank=True)
    estado_preparacion = models.CharField(
        "estado de preparacion",
        max_length=20,
        choices=EstadoPreparacion.choices,
        default=EstadoPreparacion.PENDIENTE,
    )
    fecha_creacion = models.DateTimeField("fecha de creación", auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(
        "fecha de actualización",
        auto_now=True,
    )

    class Meta:
        verbose_name = "detalle de comanda"
        verbose_name_plural = "detalles de comanda"
        ordering = ["fecha_creacion", "pk"]
        indexes = [
            models.Index(fields=["estado_preparacion", "fecha_creacion"]),
        ]

    def __str__(self):
        return f"{self.cantidad} x {self.producto}"

    @property
    def minutos_transcurridos(self):
        diferencia = timezone.now() - self.fecha_creacion
        return max(int(diferencia.total_seconds() // 60), 0)

    @property
    def esta_demorado(self):
        if self.estado_preparacion in [
            self.EstadoPreparacion.LISTO,
            self.EstadoPreparacion.ENTREGADO,
        ]:
            return False
        minutos_estimados = self.producto.tiempo_estimado_preparacion
        if minutos_estimados <= 0:
            return False
        return timezone.now() > self.fecha_creacion + timedelta(minutes=minutos_estimados)

    def save(self, *args, **kwargs):
        self.subtotal = self.precio_unitario * self.cantidad
        super().save(*args, **kwargs)
