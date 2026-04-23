import csv

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from usuarios.decorators import roles_requeridos

from .forms import (
    FormularioAperturaCaja,
    FormularioCierreCaja,
    FormularioMovimientoCaja,
)
from .models import Caja, MovimientoCaja
from .services import abrir_caja, cerrar_caja, obtener_caja_abierta, registrar_movimiento


ROLES_CAJA = ("administrador", "supervisor", "cajero")


def _resumen_medios(caja):
    totales_medio_pago = (
        caja.movimientos.values("medio_pago", "tipo")
        .annotate(total=Sum("monto"))
        .order_by("medio_pago", "tipo")
    )
    resumen_medios = {}
    etiquetas_medios = dict(MovimientoCaja.MedioPago.choices)
    for fila in totales_medio_pago:
        medio = fila["medio_pago"]
        resumen_medios.setdefault(
            medio,
            {
                "medio": medio,
                "etiqueta": etiquetas_medios.get(medio, medio),
                "ingresos": 0,
                "egresos": 0,
            },
        )
        if fila["tipo"] == MovimientoCaja.Tipo.INGRESO:
            resumen_medios[medio]["ingresos"] = fila["total"] or 0
        elif fila["tipo"] == MovimientoCaja.Tipo.EGRESO:
            resumen_medios[medio]["egresos"] = fila["total"] or 0
    return resumen_medios


@roles_requeridos(*ROLES_CAJA)
def resumen_caja(request):
    fecha = request.GET.get("fecha", "").strip()
    cajas = Caja.objects.select_related("usuario_apertura", "usuario_cierre")

    if fecha:
        cajas = cajas.filter(fecha=fecha)

    caja_abierta = obtener_caja_abierta()
    contexto = {
        "cajas": cajas[:30],
        "caja_abierta": caja_abierta,
        "fecha": fecha,
    }
    return render(request, "caja/resumen.html", contexto)


@roles_requeridos(*ROLES_CAJA)
def abrir_caja_view(request):
    formulario = FormularioAperturaCaja(request.POST or None)

    if request.method == "POST" and formulario.is_valid():
        try:
            caja = abrir_caja(
                usuario=request.user,
                fecha=formulario.cleaned_data["fecha"],
                monto_inicial=formulario.cleaned_data["monto_inicial"],
                observaciones=formulario.cleaned_data.get("observaciones", ""),
            )
        except ValidationError as exc:
            formulario.add_error(None, exc.message)
        else:
            messages.success(request, "Caja abierta correctamente.")
            return redirect("caja:detalle", pk=caja.pk)

    return render(request, "caja/apertura.html", {"formulario": formulario})


@roles_requeridos(*ROLES_CAJA)
def detalle_caja(request, pk):
    caja = get_object_or_404(
        Caja.objects.select_related("usuario_apertura", "usuario_cierre").prefetch_related(
            "movimientos__usuario",
            "movimientos__comanda",
        ),
        pk=pk,
    )
    resumen_medios = _resumen_medios(caja)

    return render(
        request,
        "caja/detalle.html",
        {
            "caja": caja,
            "resumen_medios": resumen_medios.values(),
            "formulario_movimiento": FormularioMovimientoCaja(),
            "formulario_cierre": FormularioCierreCaja(
                initial={"monto_final": caja.saldo_teorico}
            ),
        },
    )


@roles_requeridos(*ROLES_CAJA)
def imprimir_caja(request, pk):
    caja = get_object_or_404(
        Caja.objects.select_related("usuario_apertura", "usuario_cierre").prefetch_related(
            "movimientos__usuario",
            "movimientos__comanda",
        ),
        pk=pk,
    )
    return render(
        request,
        "caja/impresion.html",
        {
            "caja": caja,
            "resumen_medios": _resumen_medios(caja).values(),
        },
    )


@roles_requeridos(*ROLES_CAJA)
def exportar_caja_csv(request, pk):
    caja = get_object_or_404(
        Caja.objects.select_related("usuario_apertura", "usuario_cierre").prefetch_related(
            "movimientos__usuario",
            "movimientos__comanda",
        ),
        pk=pk,
    )
    nombre_archivo = f"caja_{caja.fecha:%Y%m%d}.csv"
    respuesta = HttpResponse(content_type="text/csv; charset=utf-8-sig")
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre_archivo}"'
    respuesta.write("\ufeff")

    writer = csv.writer(respuesta)
    writer.writerow(["Caja", caja.fecha.strftime("%d/%m/%Y")])
    writer.writerow(["Estado", caja.get_estado_display()])
    writer.writerow(["Usuario apertura", caja.usuario_apertura.nombre_visible])
    writer.writerow(["Usuario cierre", caja.usuario_cierre.nombre_visible if caja.usuario_cierre else ""])
    writer.writerow(["Monto inicial", caja.monto_inicial])
    writer.writerow(["Total ingresos", caja.total_ingresos])
    writer.writerow(["Total egresos", caja.total_egresos])
    writer.writerow(["Saldo teorico", caja.saldo_teorico])
    writer.writerow(["Monto final", caja.monto_final if caja.monto_final is not None else ""])
    writer.writerow(["Diferencia", caja.diferencia_cierre if caja.diferencia_cierre is not None else ""])
    writer.writerow([])

    writer.writerow(["Totales por medio de pago"])
    writer.writerow(["Medio", "Ingresos", "Egresos"])
    etiquetas_medios = dict(MovimientoCaja.MedioPago.choices)
    totales_medio = (
        caja.movimientos.values("medio_pago", "tipo")
        .annotate(total=Sum("monto"))
        .order_by("medio_pago", "tipo")
    )
    resumen_medios = {}
    for fila in totales_medio:
        medio = fila["medio_pago"]
        resumen_medios.setdefault(
            medio,
            {
                "etiqueta": etiquetas_medios.get(medio, medio),
                "ingresos": 0,
                "egresos": 0,
            },
        )
        if fila["tipo"] == MovimientoCaja.Tipo.INGRESO:
            resumen_medios[medio]["ingresos"] = fila["total"] or 0
        elif fila["tipo"] == MovimientoCaja.Tipo.EGRESO:
            resumen_medios[medio]["egresos"] = fila["total"] or 0

    for fila in resumen_medios.values():
        writer.writerow([fila["etiqueta"], fila["ingresos"], fila["egresos"]])

    writer.writerow([])
    writer.writerow(["Movimientos"])
    writer.writerow(
        [
            "Fecha y hora",
            "Tipo",
            "Medio de pago",
            "Concepto",
            "Monto",
            "Usuario",
            "Comanda",
            "Observaciones",
        ]
    )
    for movimiento in caja.movimientos.all():
        writer.writerow(
            [
                movimiento.fecha_hora.strftime("%d/%m/%Y %H:%M"),
                movimiento.get_tipo_display(),
                movimiento.get_medio_pago_display(),
                movimiento.concepto,
                movimiento.monto,
                movimiento.usuario.nombre_visible,
                movimiento.comanda.pk if movimiento.comanda else "",
                movimiento.observaciones,
            ]
        )

    return respuesta


@require_POST
@roles_requeridos(*ROLES_CAJA)
def registrar_movimiento_view(request, pk):
    caja = get_object_or_404(Caja, pk=pk)
    formulario = FormularioMovimientoCaja(request.POST)

    if formulario.is_valid():
        try:
            registrar_movimiento(
                caja=caja,
                usuario=request.user,
                tipo=formulario.cleaned_data["tipo"],
                medio_pago=formulario.cleaned_data["medio_pago"],
                concepto=formulario.cleaned_data["concepto"],
                monto=formulario.cleaned_data["monto"],
                observaciones=formulario.cleaned_data.get("observaciones", ""),
            )
        except ValidationError as exc:
            messages.error(request, exc.message)
        else:
            messages.success(request, "Movimiento registrado correctamente.")
    else:
        messages.error(request, "Revisá los datos del movimiento.")

    return redirect("caja:detalle", pk=caja.pk)


@require_POST
@roles_requeridos(*ROLES_CAJA)
def cerrar_caja_view(request, pk):
    caja = get_object_or_404(Caja, pk=pk)
    formulario = FormularioCierreCaja(request.POST)

    if formulario.is_valid():
        try:
            cerrar_caja(
                caja=caja,
                usuario=request.user,
                monto_final=formulario.cleaned_data["monto_final"],
                observaciones=formulario.cleaned_data.get("observaciones", ""),
            )
        except ValidationError as exc:
            messages.error(request, exc.message)
        else:
            messages.success(request, "Caja cerrada correctamente.")
    else:
        messages.error(request, "Revisá el monto final de cierre.")

    return redirect("caja:detalle", pk=caja.pk)
