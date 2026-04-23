import csv
from datetime import timedelta

from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from caja.models import Caja, MovimientoCaja
from comandas.models import Comanda, DetalleComanda
from reservas.models import Reserva
from usuarios.decorators import roles_requeridos


ROLES_REPORTES = ("administrador", "supervisor", "cajero")


def _rango_fechas(request):
    hoy = timezone.localdate()
    periodo = request.GET.get("periodo", "")

    if periodo == "semana":
        fecha_desde = hoy - timedelta(days=hoy.weekday())
        fecha_hasta = hoy
    elif periodo == "mes":
        fecha_desde = hoy.replace(day=1)
        fecha_hasta = hoy
    elif periodo == "hoy":
        fecha_desde = hoy
        fecha_hasta = hoy
    else:
        fecha_desde = request.GET.get("desde") or hoy.isoformat()
        fecha_hasta = request.GET.get("hasta") or hoy.isoformat()
        return fecha_desde, fecha_hasta, periodo

    return fecha_desde.isoformat(), fecha_hasta.isoformat(), periodo


@roles_requeridos(*ROLES_REPORTES)
def inicio_reportes(request):
    fecha_desde, fecha_hasta, periodo = _rango_fechas(request)
    datos = _consultar_reportes(fecha_desde, fecha_hasta, limitar_movimientos=True)

    return render(
        request,
        "reportes/inicio.html",
        {
            "fecha_desde": fecha_desde,
            "fecha_hasta": fecha_hasta,
            "periodo": periodo,
            **datos,
        },
    )


@roles_requeridos(*ROLES_REPORTES)
def exportar_reportes_csv(request):
    fecha_desde, fecha_hasta, _periodo = _rango_fechas(request)
    datos = _consultar_reportes(fecha_desde, fecha_hasta, limitar_movimientos=False)
    nombre_archivo = f"reportes_{fecha_desde}_a_{fecha_hasta}.csv"
    respuesta = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre_archivo}"'
    respuesta.write("\ufeff")
    escritor = csv.writer(respuesta)

    escritor.writerow(["Reporte general", f"{fecha_desde} a {fecha_hasta}"])
    escritor.writerow([])

    escritor.writerow(["Ventas por dia"])
    escritor.writerow(["Fecha", "Comandas", "Total"])
    for fila in datos["ventas_dia"]:
        escritor.writerow([fila["fecha"], fila["cantidad"], fila["total"] or 0])
    escritor.writerow([])

    escritor.writerow(["Ventas por producto"])
    escritor.writerow(["Producto", "Categoria", "Cantidad", "Total"])
    for fila in datos["ventas_producto"]:
        escritor.writerow(
            [
                fila["producto__nombre"],
                fila["producto__categoria__nombre"],
                fila["cantidad"] or 0,
                fila["total"] or 0,
            ]
        )
    escritor.writerow([])

    escritor.writerow(["Comandas por estado"])
    escritor.writerow(["Estado", "Cantidad"])
    for fila in datos["comandas_estado"]:
        escritor.writerow([fila["estado"], fila["cantidad"]])
    escritor.writerow([])

    escritor.writerow(["Reservas por fecha"])
    escritor.writerow(["Fecha", "Estado", "Reservas", "Personas"])
    for fila in datos["reservas_fecha"]:
        escritor.writerow(
            [fila["fecha"], fila["estado"], fila["cantidad"], fila["personas"] or 0]
        )
    escritor.writerow([])

    escritor.writerow(["Totales por medio de pago"])
    escritor.writerow(["Medio", "Movimientos", "Ingresos", "Egresos"])
    for fila in datos["resumen_medios_pago"]:
        escritor.writerow(
            [fila["etiqueta"], fila["cantidad"], fila["ingresos"], fila["egresos"]]
        )
    escritor.writerow([])

    escritor.writerow(["Movimientos de caja"])
    escritor.writerow(
        ["Fecha y hora", "Tipo", "Medio", "Concepto", "Usuario", "Monto", "Comanda"]
    )
    for movimiento in datos["movimientos_caja"]:
        escritor.writerow(
            [
                timezone.localtime(movimiento.fecha_hora).strftime("%d/%m/%Y %H:%M"),
                movimiento.get_tipo_display(),
                movimiento.get_medio_pago_display(),
                movimiento.concepto,
                movimiento.usuario.nombre_visible,
                movimiento.monto,
                movimiento.comanda_id or "",
            ]
        )
    escritor.writerow([])

    escritor.writerow(["Resumen diario de caja"])
    escritor.writerow(
        ["Fecha", "Estado", "Inicial", "Ingresos", "Egresos", "Saldo", "Final"]
    )
    for caja in datos["resumen_caja"]:
        escritor.writerow(
            [
                caja.fecha,
                caja.get_estado_display(),
                caja.monto_inicial,
                caja.total_ingresos,
                caja.total_egresos,
                caja.saldo_teorico,
                caja.monto_final if caja.monto_final is not None else "",
            ]
        )

    return respuesta


def _consultar_reportes(fecha_desde, fecha_hasta, limitar_movimientos):
    ventas_dia = (
        MovimientoCaja.objects.filter(
            tipo=MovimientoCaja.Tipo.INGRESO,
            comanda__isnull=False,
            fecha_hora__date__gte=fecha_desde,
            fecha_hora__date__lte=fecha_hasta,
        )
        .annotate(fecha=TruncDate("fecha_hora"))
        .values("fecha")
        .annotate(total=Sum("monto"), cantidad=Count("id"))
        .order_by("fecha")
    )

    ventas_producto = (
        DetalleComanda.objects.filter(
            comanda__estado=Comanda.Estado.CERRADA,
            comanda__fecha_cierre__date__gte=fecha_desde,
            comanda__fecha_cierre__date__lte=fecha_hasta,
        )
        .values("producto__nombre", "producto__categoria__nombre")
        .annotate(cantidad=Sum("cantidad"), total=Sum("subtotal"))
        .order_by("-total", "producto__nombre")
    )

    comandas_estado = (
        Comanda.objects.filter(
            fecha_apertura__date__gte=fecha_desde,
            fecha_apertura__date__lte=fecha_hasta,
        )
        .values("estado")
        .annotate(cantidad=Count("id"))
        .order_by("estado")
    )

    reservas_fecha = (
        Reserva.objects.filter(fecha__gte=fecha_desde, fecha__lte=fecha_hasta)
        .values("fecha", "estado")
        .annotate(cantidad=Count("id"), personas=Sum("cantidad_personas"))
        .order_by("fecha", "estado")
    )

    movimientos_caja = (
        MovimientoCaja.objects.select_related("caja", "usuario", "comanda")
        .filter(fecha_hora__date__gte=fecha_desde, fecha_hora__date__lte=fecha_hasta)
        .order_by("-fecha_hora")
    )
    if limitar_movimientos:
        movimientos_caja = movimientos_caja[:100]

    medios_pago = (
        MovimientoCaja.objects.filter(
            fecha_hora__date__gte=fecha_desde,
            fecha_hora__date__lte=fecha_hasta,
        )
        .values("medio_pago", "tipo")
        .annotate(total=Sum("monto"), cantidad=Count("id"))
        .order_by("medio_pago", "tipo")
    )
    etiquetas_medios = dict(MovimientoCaja.MedioPago.choices)
    resumen_medios_pago = {}
    for fila in medios_pago:
        medio = fila["medio_pago"]
        resumen_medios_pago.setdefault(
            medio,
            {
                "etiqueta": etiquetas_medios.get(medio, medio),
                "ingresos": 0,
                "egresos": 0,
                "cantidad": 0,
            },
        )
        resumen_medios_pago[medio]["cantidad"] += fila["cantidad"]
        if fila["tipo"] == MovimientoCaja.Tipo.INGRESO:
            resumen_medios_pago[medio]["ingresos"] = fila["total"] or 0
        elif fila["tipo"] == MovimientoCaja.Tipo.EGRESO:
            resumen_medios_pago[medio]["egresos"] = fila["total"] or 0

    resumen_caja = (
        Caja.objects.select_related("usuario_apertura", "usuario_cierre")
        .filter(fecha__gte=fecha_desde, fecha__lte=fecha_hasta)
        .order_by("-fecha")
    )

    totales = MovimientoCaja.objects.filter(
        fecha_hora__date__gte=fecha_desde,
        fecha_hora__date__lte=fecha_hasta,
    ).values("tipo").annotate(total=Sum("monto"))

    total_ingresos = sum(
        (fila["total"] or 0)
        for fila in totales
        if fila["tipo"] == MovimientoCaja.Tipo.INGRESO
    )
    total_egresos = sum(
        (fila["total"] or 0)
        for fila in totales
        if fila["tipo"] == MovimientoCaja.Tipo.EGRESO
    )

    return {
        "ventas_dia": ventas_dia,
        "ventas_producto": ventas_producto,
        "comandas_estado": comandas_estado,
        "reservas_fecha": reservas_fecha,
        "movimientos_caja": movimientos_caja,
        "resumen_medios_pago": resumen_medios_pago.values(),
        "resumen_caja": resumen_caja,
        "total_ingresos": total_ingresos,
        "total_egresos": total_egresos,
    }
