from django.db import models

from mesas.models import Mesa


class Reserva(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        CONFIRMADA = "confirmada", "Confirmada"
        CANCELADA = "cancelada", "Cancelada"
        ASISTIO = "asistio", "Asistió"
        NO_ASISTIO = "no_asistio", "No asistió"

    nombre_cliente = models.CharField("nombre del cliente", max_length=140)
    telefono = models.CharField("teléfono", max_length=30)
    fecha = models.DateField("fecha")
    hora = models.TimeField("hora")
    cantidad_personas = models.PositiveIntegerField("cantidad de personas")
    mesa = models.ForeignKey(
        Mesa,
        verbose_name="mesa",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reservas",
    )
    observaciones = models.TextField("observaciones", blank=True)
    estado = models.CharField(
        "estado",
        max_length=20,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )
    fecha_creacion = models.DateTimeField("fecha de creación", auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(
        "fecha de actualización",
        auto_now=True,
    )

    class Meta:
        verbose_name = "reserva"
        verbose_name_plural = "reservas"
        ordering = ["fecha", "hora", "nombre_cliente"]
        indexes = [
            models.Index(fields=["fecha", "estado"]),
            models.Index(fields=["mesa", "fecha", "hora"]),
        ]

    def __str__(self):
        return f"{self.nombre_cliente} - {self.fecha:%d/%m/%Y} {self.hora:%H:%M}"
