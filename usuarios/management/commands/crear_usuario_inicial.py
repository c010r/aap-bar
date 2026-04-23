from getpass import getpass

from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError

from usuarios.models import Usuario


class Command(BaseCommand):
    help = "Crea un usuario inicial para ingresar al sistema."

    def add_arguments(self, parser):
        parser.add_argument("--email", type=str, help="Email de acceso")
        parser.add_argument("--nombre", type=str, default="", help="Nombres")
        parser.add_argument("--apellido", type=str, default="", help="Apellidos")
        parser.add_argument(
            "--rol",
            type=str,
            default=Usuario.Rol.ADMINISTRADOR,
            choices=[rol for rol, _ in Usuario.Rol.choices],
            help="Rol del usuario",
        )

    def handle(self, *args, **options):
        email = options["email"] or input("Email: ").strip()
        nombre = options["nombre"] or input("Nombres: ").strip()
        apellido = options["apellido"]
        rol = options["rol"]

        if not email:
            raise CommandError("El email es obligatorio.")
        if not nombre:
            raise CommandError("Los nombres son obligatorios.")

        password = getpass("Contraseña: ")
        repetir_password = getpass("Repetir contraseña: ")

        if password != repetir_password:
            raise CommandError("Las contraseñas no coinciden.")
        if len(password) < 8:
            raise CommandError("La contraseña debe tener al menos 8 caracteres.")

        try:
            usuario = Usuario.objects.create_user(
                email=email,
                password=password,
                nombres=nombre,
                apellidos=apellido,
                rol=rol,
            )
        except IntegrityError as exc:
            raise CommandError("Ya existe un usuario con ese email.") from exc

        self.stdout.write(
            self.style.SUCCESS(
                f"Usuario creado correctamente: {usuario.email} ({usuario.get_rol_display()})"
            )
        )
