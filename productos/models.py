from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class CategoriaProducto(models.Model):
    nombre = models.CharField("nombre", max_length=100, unique=True)
    descripcion = models.TextField("descripción", blank=True)
    activo = models.BooleanField("activo", default=True)
    fecha_creacion = models.DateTimeField("fecha de creación", auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(
        "fecha de actualización",
        auto_now=True,
    )

    class Meta:
        verbose_name = "categoría de producto"
        verbose_name_plural = "categorías de productos"
        ordering = ["nombre"]
        indexes = [
            models.Index(fields=["activo", "nombre"]),
        ]

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    categoria = models.ForeignKey(
        CategoriaProducto,
        verbose_name="categoría",
        on_delete=models.PROTECT,
        related_name="productos",
    )
    nombre = models.CharField("nombre", max_length=140)
    descripcion = models.TextField("descripción", blank=True)
    precio = models.DecimalField(
        "precio",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    costo = models.DecimalField(
        "costo",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    disponible = models.BooleanField("disponible", default=True)
    imagen = models.FileField("imagen", upload_to="productos/", blank=True)
    tiempo_estimado_preparacion = models.PositiveIntegerField(
        "tiempo estimado de preparación",
        default=0,
        help_text="Tiempo expresado en minutos.",
    )
    stock_controlado = models.BooleanField("stock controlado", default=False)
    activo = models.BooleanField("activo", default=True)
    fecha_creacion = models.DateTimeField("fecha de creación", auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(
        "fecha de actualización",
        auto_now=True,
    )

    class Meta:
        verbose_name = "producto"
        verbose_name_plural = "productos"
        ordering = ["categoria__nombre", "nombre"]
        constraints = [
            models.UniqueConstraint(
                fields=["categoria", "nombre"],
                name="producto_unico_por_categoria",
            )
        ]
        indexes = [
            models.Index(fields=["activo", "disponible"]),
            models.Index(fields=["nombre"]),
        ]

    def __str__(self):
        return self.nombre

    @property
    def margen(self):
        return self.precio - self.costo
