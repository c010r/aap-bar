from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def _crear_usuario(self, email, password, **extra_fields):
        if not email:
            raise ValueError("El email es obligatorio.")
        email = self.normalize_email(email)
        usuario = self.model(email=email, **extra_fields)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("rol", Usuario.Rol.MOZO)
        return self._crear_usuario(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("rol", Usuario.Rol.ADMINISTRADOR)
        return self._crear_usuario(email, password, **extra_fields)


class Usuario(AbstractBaseUser):
    class Rol(models.TextChoices):
        ADMINISTRADOR = "administrador", "Administrador"
        CAJERO = "cajero", "Cajero"
        MOZO = "mozo", "Mozo"
        SUPERVISOR = "supervisor", "Supervisor"

    email = models.EmailField("email", unique=True)
    nombres = models.CharField("nombres", max_length=150)
    apellidos = models.CharField("apellidos", max_length=150, blank=True)
    rol = models.CharField(
        "rol",
        max_length=20,
        choices=Rol.choices,
        default=Rol.MOZO,
    )
    telefono = models.CharField("teléfono", max_length=30, blank=True)
    debe_cambiar_password = models.BooleanField(
        "debe cambiar contraseña",
        default=False,
    )
    activo = models.BooleanField("activo", default=True)
    fecha_alta = models.DateTimeField("fecha de alta", auto_now_add=True)
    fecha_actualizacion = models.DateTimeField("fecha de actualización", auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nombres"]

    objects = UsuarioManager()

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
        ordering = ["nombres", "apellidos", "email"]

    def __str__(self):
        nombre = self.get_full_name()
        return nombre if nombre else self.email

    @property
    def is_active(self):
        return self.activo

    @property
    def is_staff(self):
        return False

    @property
    def is_superuser(self):
        return self.rol == self.Rol.ADMINISTRADOR

    def has_perm(self, permiso, objeto=None):
        return self.is_superuser

    def has_module_perms(self, app_label):
        return self.is_superuser

    def get_full_name(self):
        return f"{self.nombres} {self.apellidos}".strip()

    def get_short_name(self):
        return self.nombres

    @property
    def nombre_visible(self):
        return self.get_full_name() or self.email
