from django.db import models
from urllib.parse import urlencode


class Mesa(models.Model):
    class Estado(models.TextChoices):
        LIBRE = "libre", "Libre"
        OCUPADA = "ocupada", "Ocupada"
        RESERVADA = "reservada", "Reservada"
        INACTIVA = "inactiva", "Inactiva"

    nombre = models.CharField("número o nombre", max_length=40, unique=True)
    capacidad = models.PositiveIntegerField("capacidad")
    sector = models.CharField("ubicación o sector", max_length=80, blank=True)
    estado = models.CharField(
        "estado",
        max_length=20,
        choices=Estado.choices,
        default=Estado.LIBRE,
    )
    activa = models.BooleanField("activa", default=True)
    fecha_creacion = models.DateTimeField("fecha de creación", auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(
        "fecha de actualización",
        auto_now=True,
    )

    class Meta:
        verbose_name = "mesa"
        verbose_name_plural = "mesas"
        ordering = ["sector", "nombre"]
        indexes = [
            models.Index(fields=["activa", "estado"]),
            models.Index(fields=["sector"]),
        ]

    def __str__(self):
        return f"Mesa {self.nombre}"

    def url_menu_publico(self, base_url):
        separador = "&" if "?" in base_url else "?"
        return f"{base_url}{separador}{urlencode({'mesa': self.pk})}"
