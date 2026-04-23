from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from mesas.models import Mesa
from productos.models import Producto

from .models import Comanda, DetalleComanda


def validar_mesa_para_comanda(mesa):
    if not mesa.activa or mesa.estado == Mesa.Estado.INACTIVA:
        raise ValidationError("No se puede abrir una comanda en una mesa inactiva.")
    if Comanda.objects.filter(mesa=mesa, estado=Comanda.Estado.ABIERTA).exists():
        raise ValidationError("La mesa ya tiene una comanda abierta.")


@transaction.atomic
def abrir_comanda(mesa, usuario, observaciones=""):
    validar_mesa_para_comanda(mesa)
    try:
        comanda = Comanda.objects.create(
            mesa=mesa,
            usuario=usuario,
            observaciones=observaciones,
        )
    except IntegrityError as exc:
        raise ValidationError("La mesa ya tiene una comanda abierta.") from exc
    mesa.estado = Mesa.Estado.OCUPADA
    mesa.save(update_fields=["estado", "fecha_actualizacion"])
    return comanda


@transaction.atomic
def agregar_producto(comanda, producto, cantidad, observaciones=""):
    if not comanda.esta_abierta:
        raise ValidationError("Solo se pueden agregar productos a una comanda abierta.")
    if not producto.activo or not producto.disponible:
        raise ValidationError("El producto no está disponible.")
    if cantidad <= 0:
        raise ValidationError("La cantidad debe ser mayor a cero.")

    detalle = DetalleComanda.objects.create(
        comanda=comanda,
        producto=producto,
        cantidad=cantidad,
        precio_unitario=producto.precio,
        subtotal=producto.precio * cantidad,
        observaciones=observaciones,
    )
    return detalle


@transaction.atomic
def actualizar_detalle(detalle, cantidad, observaciones=""):
    if not detalle.comanda.esta_abierta:
        raise ValidationError("Solo se pueden editar ítems de una comanda abierta.")
    if cantidad <= 0:
        raise ValidationError("La cantidad debe ser mayor a cero.")
    detalle.cantidad = cantidad
    detalle.observaciones = observaciones
    detalle.save(update_fields=["cantidad", "observaciones", "subtotal", "fecha_actualizacion"])
    return detalle


@transaction.atomic
def cambiar_estado_preparacion(detalle, estado_preparacion):
    if not detalle.comanda.esta_abierta:
        raise ValidationError("Solo se pueden actualizar items de una comanda abierta.")
    estados_validos = [estado for estado, _etiqueta in DetalleComanda.EstadoPreparacion.choices]
    if estado_preparacion not in estados_validos:
        raise ValidationError("El estado de preparacion no es valido.")

    detalle.estado_preparacion = estado_preparacion
    detalle.save(update_fields=["estado_preparacion", "fecha_actualizacion"])
    return detalle


@transaction.atomic
def eliminar_detalle(detalle):
    if not detalle.comanda.esta_abierta:
        raise ValidationError("Solo se pueden eliminar ítems de una comanda abierta.")
    detalle.delete()


@transaction.atomic
def cerrar_comanda(comanda, medio_pago=None):
    if not comanda.esta_abierta:
        raise ValidationError("Solo se puede cerrar una comanda abierta.")
    if not comanda.detalles.exists():
        raise ValidationError("No se puede cerrar una comanda sin productos.")

    comanda.estado = Comanda.Estado.CERRADA
    comanda.fecha_cierre = timezone.now()
    comanda.save(update_fields=["estado", "fecha_cierre", "fecha_actualizacion"])

    if comanda.mesa.estado == Mesa.Estado.OCUPADA:
        comanda.mesa.estado = Mesa.Estado.LIBRE
        comanda.mesa.save(update_fields=["estado", "fecha_actualizacion"])

    registrar_ingreso_en_caja_si_corresponde(comanda, medio_pago=medio_pago)
    return comanda


@transaction.atomic
def anular_comanda(comanda):
    if not comanda.esta_abierta:
        raise ValidationError("Solo se puede anular una comanda abierta.")

    comanda.estado = Comanda.Estado.ANULADA
    comanda.fecha_cierre = timezone.now()
    comanda.save(update_fields=["estado", "fecha_cierre", "fecha_actualizacion"])

    if comanda.mesa.estado == Mesa.Estado.OCUPADA:
        comanda.mesa.estado = Mesa.Estado.LIBRE
        comanda.mesa.save(update_fields=["estado", "fecha_actualizacion"])

    return comanda


def registrar_ingreso_en_caja_si_corresponde(comanda, medio_pago=None):
    from caja.models import MovimientoCaja
    from caja.services import obtener_caja_abierta, registrar_movimiento

    if hasattr(comanda, "movimiento_caja"):
        return None

    caja_abierta = obtener_caja_abierta()
    if caja_abierta is None:
        return None

    return registrar_movimiento(
        caja=caja_abierta,
        usuario=comanda.usuario,
        tipo=MovimientoCaja.Tipo.INGRESO,
        medio_pago=medio_pago or MovimientoCaja.MedioPago.EFECTIVO,
        concepto=f"Venta comanda #{comanda.pk}",
        monto=comanda.total,
        observaciones=f"Mesa {comanda.mesa.nombre}",
        comanda=comanda,
    )
