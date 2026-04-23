from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone

from .models import Caja, MovimientoCaja


def obtener_caja_abierta():
    return Caja.objects.filter(estado=Caja.Estado.ABIERTA).first()


def recalcular_totales(caja):
    totales = caja.movimientos.values("tipo").annotate(total=Sum("monto"))
    ingresos = Decimal("0.00")
    egresos = Decimal("0.00")

    for fila in totales:
        if fila["tipo"] == MovimientoCaja.Tipo.INGRESO:
            ingresos = fila["total"] or Decimal("0.00")
        elif fila["tipo"] == MovimientoCaja.Tipo.EGRESO:
            egresos = fila["total"] or Decimal("0.00")

    caja.total_ingresos = ingresos
    caja.total_egresos = egresos
    caja.save(update_fields=["total_ingresos", "total_egresos", "fecha_actualizacion"])
    return caja


@transaction.atomic
def abrir_caja(usuario, fecha, monto_inicial, observaciones=""):
    if Caja.objects.filter(estado=Caja.Estado.ABIERTA).exists():
        raise ValidationError("Ya existe una caja abierta.")
    if Caja.objects.filter(fecha=fecha).exists():
        raise ValidationError("Ya existe una caja registrada para esa fecha.")

    try:
        return Caja.objects.create(
            fecha=fecha,
            usuario_apertura=usuario,
            monto_inicial=monto_inicial,
            observaciones=observaciones,
        )
    except IntegrityError as exc:
        raise ValidationError("Ya existe una caja abierta o registrada para esa fecha.") from exc


@transaction.atomic
def registrar_movimiento(
    caja,
    usuario,
    tipo,
    concepto,
    monto,
    observaciones="",
    comanda=None,
    medio_pago=MovimientoCaja.MedioPago.EFECTIVO,
):
    if not caja.esta_abierta:
        raise ValidationError("No se pueden registrar movimientos en una caja cerrada.")
    if monto <= 0:
        raise ValidationError("El monto debe ser mayor a cero.")

    movimiento = MovimientoCaja.objects.create(
        caja=caja,
        usuario=usuario,
        tipo=tipo,
        medio_pago=medio_pago,
        concepto=concepto,
        monto=monto,
        observaciones=observaciones,
        comanda=comanda,
    )
    recalcular_totales(caja)
    return movimiento


@transaction.atomic
def cerrar_caja(caja, usuario, monto_final, observaciones=""):
    if not caja.esta_abierta:
        raise ValidationError("No se puede cerrar una caja que no está abierta.")
    if monto_final < 0:
        raise ValidationError("El monto final no puede ser negativo.")

    recalcular_totales(caja)
    caja.usuario_cierre = usuario
    caja.monto_final = monto_final
    caja.estado = Caja.Estado.CERRADA
    caja.fecha_cierre = timezone.now()
    if observaciones:
        caja.observaciones = (
            f"{caja.observaciones}\n{observaciones}".strip()
            if caja.observaciones
            else observaciones
        )
    caja.save(
        update_fields=[
            "usuario_cierre",
            "monto_final",
            "estado",
            "fecha_cierre",
            "observaciones",
            "fecha_actualizacion",
        ]
    )
    return caja
