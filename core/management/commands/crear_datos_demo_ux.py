from datetime import time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from caja.models import Caja, MovimientoCaja
from caja.services import recalcular_totales
from comandas.models import Comanda, DetalleComanda
from core.models import ConfiguracionNegocio
from empleados.models import Empleado
from mesas.models import Mesa
from productos.models import CategoriaProducto, Producto
from reservas.models import Reserva
from usuarios.models import Usuario


class Command(BaseCommand):
    help = "Crea datos demo idempotentes para revisar UX/UI con pantallas pobladas."

    def add_arguments(self, parser):
        parser.add_argument(
            "--email",
            default="admin@restopub.local",
            help="Usuario que se usara como operador de datos demo.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            usuario = Usuario.objects.get(email=options["email"])
        except Usuario.DoesNotExist as exc:
            raise CommandError(
                f"No existe el usuario {options['email']}. Crea un usuario inicial primero."
            ) from exc

        hoy = timezone.localdate()

        configuracion = ConfiguracionNegocio.obtener()
        configuracion.nombre = "Backyard Resto Pub"
        configuracion.subtitulo_menu = "Carta"
        configuracion.descripcion_menu = "Opciones destacadas para probar el menu digital."
        configuracion.telefono = "09857108"
        configuracion.horario_atencion = "Martes a domingo, 19:00 a 01:00"
        configuracion.direccion = "Demo UX 123"
        configuracion.menu_publico_activo = True
        configuracion.mostrar_precios = True
        configuracion.save()

        categoria_principales, _ = CategoriaProducto.objects.update_or_create(
            nombre="Demo UX - Principales",
            defaults={
                "descripcion": "Platos de alta salida para comedor.",
                "activo": True,
            },
        )
        categoria_bebidas, _ = CategoriaProducto.objects.update_or_create(
            nombre="Demo UX - Barra",
            defaults={
                "descripcion": "Bebidas y tragos de preparacion rapida.",
                "activo": True,
            },
        )

        productos = [
            (
                categoria_principales,
                "Demo UX Burger",
                "Pan brioche, carne, cheddar, cebolla crispy y papas.",
                Decimal("420.00"),
                Decimal("210.00"),
                18,
            ),
            (
                categoria_principales,
                "Demo UX Pizza Margarita",
                "Salsa de tomate, muzzarella, albahaca y aceite de oliva.",
                Decimal("360.00"),
                Decimal("150.00"),
                15,
            ),
            (
                categoria_bebidas,
                "Demo UX Limonada",
                "Limonada fresca con menta y jengibre.",
                Decimal("180.00"),
                Decimal("55.00"),
                5,
            ),
        ]
        productos_creados = []
        for categoria, nombre, descripcion, precio, costo, minutos in productos:
            producto, _ = Producto.objects.update_or_create(
                categoria=categoria,
                nombre=nombre,
                defaults={
                    "descripcion": descripcion,
                    "precio": precio,
                    "costo": costo,
                    "disponible": True,
                    "tiempo_estimado_preparacion": minutos,
                    "stock_controlado": False,
                    "activo": True,
                },
            )
            productos_creados.append(producto)

        mesa_uno, _ = Mesa.objects.update_or_create(
            nombre="Demo UX 1",
            defaults={
                "capacidad": 4,
                "sector": "Salon",
                "estado": Mesa.Estado.OCUPADA,
                "activa": True,
            },
        )
        Mesa.objects.update_or_create(
            nombre="Demo UX 2",
            defaults={
                "capacidad": 2,
                "sector": "Barra",
                "estado": Mesa.Estado.LIBRE,
                "activa": True,
            },
        )
        Mesa.objects.update_or_create(
            nombre="Demo UX 3",
            defaults={
                "capacidad": 6,
                "sector": "Terraza",
                "estado": Mesa.Estado.RESERVADA,
                "activa": True,
            },
        )

        Reserva.objects.update_or_create(
            nombre_cliente="Demo UX Valentina",
            fecha=hoy,
            hora=time(21, 0),
            defaults={
                "telefono": "099123456",
                "cantidad_personas": 4,
                "mesa": mesa_uno,
                "observaciones": "Prefiere mesa cerca de la ventana.",
                "estado": Reserva.Estado.CONFIRMADA,
            },
        )

        Empleado.objects.update_or_create(
            cedula="DEMO-UX-001",
            defaults={
                "nombres": "Demo",
                "apellidos": "Mozo UX",
                "telefono": "098000001",
                "email": "demo.mozo@example.com",
                "direccion": "Demo UX 123",
                "fecha_ingreso": hoy - timedelta(days=120),
                "cargo": Empleado.Cargo.MOZO,
                "salario": Decimal("180.00"),
                "activo": True,
                "puede_acceder_al_sistema": True,
                "usuario": usuario if not hasattr(usuario, "empleado") else None,
            },
        )

        comanda, _ = Comanda.objects.get_or_create(
            mesa=mesa_uno,
            estado=Comanda.Estado.ABIERTA,
            defaults={
                "usuario": usuario,
                "observaciones": "Demo UX: mesa con items en preparacion.",
            },
        )
        if comanda.usuario_id != usuario.pk:
            comanda.usuario = usuario
            comanda.save(update_fields=["usuario", "fecha_actualizacion"])

        for idx, producto in enumerate(productos_creados[:2]):
            detalle = comanda.detalles.filter(producto=producto).first()
            if detalle is None:
                DetalleComanda.objects.create(
                    comanda=comanda,
                    producto=producto,
                    cantidad=1 + idx,
                    precio_unitario=producto.precio,
                    subtotal=producto.precio * (1 + idx),
                    observaciones="Sin cebolla" if idx == 0 else "",
                    estado_preparacion=(
                        DetalleComanda.EstadoPreparacion.PREPARANDO
                        if idx == 0
                        else DetalleComanda.EstadoPreparacion.PENDIENTE
                    ),
                )

        caja = Caja.objects.filter(fecha=hoy).first()
        if caja is None and not Caja.objects.filter(estado=Caja.Estado.ABIERTA).exists():
            caja = Caja.objects.create(
                fecha=hoy,
                usuario_apertura=usuario,
                monto_inicial=Decimal("1500.00"),
                observaciones="Caja demo UX para revision visual.",
            )

        if caja is not None and caja.esta_abierta:
            MovimientoCaja.objects.update_or_create(
                caja=caja,
                concepto="Demo UX venta mostrador",
                defaults={
                    "usuario": usuario,
                    "tipo": MovimientoCaja.Tipo.INGRESO,
                    "medio_pago": MovimientoCaja.MedioPago.EFECTIVO,
                    "monto": Decimal("980.00"),
                    "observaciones": "Movimiento demo para dashboard y reportes.",
                },
            )
            recalcular_totales(caja)

        self.stdout.write(self.style.SUCCESS("Datos demo UX listos."))
