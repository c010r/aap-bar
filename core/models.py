from django.db import models


class ConfiguracionNegocio(models.Model):
    nombre = models.CharField("nombre del negocio", max_length=140, default="Resto Pub")
    subtitulo_menu = models.CharField(
        "subtítulo del menú",
        max_length=160,
        default="Menú digital",
    )
    descripcion_menu = models.TextField(
        "descripción del menú",
        blank=True,
        default="Conocé nuestras opciones disponibles.",
    )
    telefono = models.CharField("teléfono", max_length=40, blank=True)
    whatsapp = models.CharField("WhatsApp", max_length=40, blank=True)
    email = models.EmailField("email", blank=True)
    direccion = models.CharField("dirección", max_length=220, blank=True)
    horario_atencion = models.CharField(
        "horario de atención",
        max_length=180,
        blank=True,
    )
    instagram = models.URLField("Instagram", blank=True)
    url_menu_publico = models.URLField(
        "URL pública del menú",
        blank=True,
        default="http://menu.localhost:8000/",
    )
    color_principal = models.CharField(
        "color principal",
        max_length=20,
        default="#14213d",
    )
    mostrar_precios = models.BooleanField("mostrar precios en menú", default=True)
    menu_publico_activo = models.BooleanField("menú público activo", default=True)
    fecha_actualizacion = models.DateTimeField(
        "fecha de actualización",
        auto_now=True,
    )

    class Meta:
        verbose_name = "configuración del negocio"
        verbose_name_plural = "configuración del negocio"

    def __str__(self):
        return self.nombre

    @classmethod
    def obtener(cls):
        configuracion, _ = cls.objects.get_or_create(pk=1)
        return configuracion
