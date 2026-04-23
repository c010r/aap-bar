from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from caja.models import MovimientoCaja
from core.models import ConfiguracionNegocio

from usuarios.decorators import roles_requeridos

from .forms import (
    FormularioAperturaComanda,
    FormularioDetalleComanda,
    FormularioEditarDetalleComanda,
)
from .models import Comanda, DetalleComanda
from .services import (
    agregar_producto,
    anular_comanda,
    actualizar_detalle,
    abrir_comanda,
    cambiar_estado_preparacion,
    cerrar_comanda,
    eliminar_detalle,
)


ROLES_VER_COMANDAS = ("administrador", "supervisor", "cajero", "mozo")
ROLES_OPERAR_COMANDAS = ("administrador", "supervisor", "cajero", "mozo")
ROLES_ANULAR_COMANDAS = ("administrador", "supervisor")
ROLES_COCINA = ("administrador", "supervisor", "mozo")


@roles_requeridos(*ROLES_VER_COMANDAS)
def lista_comandas(request):
    estado = request.GET.get("estado", Comanda.Estado.ABIERTA)
    busqueda = request.GET.get("q", "").strip()

    comandas = (
        Comanda.objects.select_related("mesa", "usuario")
        .prefetch_related("detalles")
        .all()
    )

    if estado:
        comandas = comandas.filter(estado=estado)

    if busqueda:
        comandas = comandas.filter(
            Q(mesa__nombre__icontains=busqueda)
            | Q(usuario__nombres__icontains=busqueda)
            | Q(usuario__apellidos__icontains=busqueda)
            | Q(observaciones__icontains=busqueda)
        )

    contexto = {
        "comandas": comandas,
        "estado": estado,
        "busqueda": busqueda,
        "estados": Comanda.Estado.choices,
    }
    return render(request, "comandas/lista.html", contexto)


@roles_requeridos(*ROLES_COCINA)
def panel_cocina(request):
    estado_item = request.GET.get("estado_item", "todos")
    estados_validos = [estado for estado, _etiqueta in DetalleComanda.EstadoPreparacion.choices]
    if estado_item not in estados_validos and estado_item != "todos":
        estado_item = "todos"

    detalles = DetalleComanda.objects.select_related(
        "producto",
        "producto__categoria",
    ).order_by("fecha_creacion", "pk")
    if estado_item != "todos":
        detalles = detalles.filter(estado_preparacion=estado_item)

    comandas = (
        Comanda.objects.filter(estado=Comanda.Estado.ABIERTA)
        .select_related("mesa", "usuario")
        .prefetch_related(
            Prefetch("detalles", queryset=detalles),
        )
        .order_by("fecha_apertura")
    )
    if estado_item != "todos":
        comandas = comandas.filter(detalles__estado_preparacion=estado_item).distinct()

    conteos_items = dict(
        DetalleComanda.objects.filter(comanda__estado=Comanda.Estado.ABIERTA)
        .values("estado_preparacion")
        .annotate(cantidad=Count("id"))
        .values_list("estado_preparacion", "cantidad")
    )
    items_abiertos = DetalleComanda.objects.filter(
        comanda__estado=Comanda.Estado.ABIERTA,
    ).select_related("producto")
    total_items_demorados = sum(1 for detalle in items_abiertos if detalle.esta_demorado)
    filtros_estado = [
        {
            "valor": "todos",
            "etiqueta": "Todos",
            "cantidad": sum(conteos_items.values()),
        }
    ]
    filtros_estado.extend(
        {
            "valor": estado,
            "etiqueta": etiqueta,
            "cantidad": conteos_items.get(estado, 0),
        }
        for estado, etiqueta in DetalleComanda.EstadoPreparacion.choices
    )

    return render(
        request,
        "comandas/panel_cocina.html",
        {
            "comandas": comandas,
            "total_comandas": comandas.count(),
            "total_items_demorados": total_items_demorados,
            "estado_item": estado_item,
            "filtros_estado": filtros_estado,
        },
    )


@roles_requeridos(*ROLES_OPERAR_COMANDAS)
def abrir_comanda_view(request):
    initial = {}
    mesa_id = request.GET.get("mesa")
    if request.method == "GET" and mesa_id:
        initial["mesa"] = mesa_id
    formulario = FormularioAperturaComanda(request.POST or None, initial=initial)

    if request.method == "POST" and formulario.is_valid():
        try:
            comanda = abrir_comanda(
                mesa=formulario.cleaned_data["mesa"],
                usuario=request.user,
                observaciones=formulario.cleaned_data.get("observaciones", ""),
            )
        except ValidationError as exc:
            formulario.add_error(None, exc.message)
        else:
            messages.success(request, "Comanda abierta correctamente.")
            return redirect("comandas:detalle", pk=comanda.pk)

    return render(
        request,
        "comandas/formulario_apertura.html",
        {"formulario": formulario},
    )


@roles_requeridos(*ROLES_VER_COMANDAS)
def detalle_comanda(request, pk):
    comanda = get_object_or_404(
        Comanda.objects.select_related("mesa", "usuario").prefetch_related(
            "detalles__producto",
            "detalles__producto__categoria",
        ),
        pk=pk,
    )
    formulario_detalle = FormularioDetalleComanda()
    return render(
        request,
        "comandas/detalle.html",
        {
            "comanda": comanda,
            "formulario_detalle": formulario_detalle,
            "medios_pago": MovimientoCaja.MedioPago.choices,
        },
    )


@roles_requeridos(*ROLES_VER_COMANDAS)
def ticket_comanda(request, pk):
    comanda = get_object_or_404(
        Comanda.objects.select_related(
            "mesa",
            "usuario",
            "movimiento_caja",
        ).prefetch_related(
            "detalles__producto",
            "detalles__producto__categoria",
        ),
        pk=pk,
    )
    return render(
        request,
        "comandas/ticket.html",
        {
            "comanda": comanda,
            "configuracion": ConfiguracionNegocio.obtener(),
        },
    )


@require_POST
@roles_requeridos(*ROLES_OPERAR_COMANDAS)
def agregar_detalle(request, pk):
    comanda = get_object_or_404(Comanda, pk=pk)
    formulario = FormularioDetalleComanda(request.POST)

    if formulario.is_valid():
        try:
            agregar_producto(
                comanda=comanda,
                producto=formulario.cleaned_data["producto"],
                cantidad=formulario.cleaned_data["cantidad"],
                observaciones=formulario.cleaned_data.get("observaciones", ""),
            )
        except ValidationError as exc:
            messages.error(request, exc.message)
        else:
            messages.success(request, "Producto agregado a la comanda.")
    else:
        messages.error(request, "Revisá el producto y la cantidad ingresada.")

    return redirect("comandas:detalle", pk=comanda.pk)


@require_POST
@roles_requeridos(*ROLES_OPERAR_COMANDAS)
def editar_detalle(request, pk):
    detalle = get_object_or_404(DetalleComanda.objects.select_related("comanda"), pk=pk)
    formulario = FormularioEditarDetalleComanda(request.POST, instance=detalle)

    if formulario.is_valid():
        try:
            actualizar_detalle(
                detalle=detalle,
                cantidad=formulario.cleaned_data["cantidad"],
                observaciones=formulario.cleaned_data.get("observaciones", ""),
            )
        except ValidationError as exc:
            messages.error(request, exc.message)
        else:
            messages.success(request, "Ítem actualizado correctamente.")
    else:
        messages.error(request, "La cantidad debe ser mayor a cero.")

    return redirect("comandas:detalle", pk=detalle.comanda.pk)


@require_POST
@roles_requeridos(*ROLES_COCINA)
def cambiar_estado_detalle(request, pk):
    detalle = get_object_or_404(
        DetalleComanda.objects.select_related("comanda"),
        pk=pk,
    )
    estado = request.POST.get("estado_preparacion")
    siguiente = request.POST.get("siguiente") or "cocina"
    filtro = request.POST.get("filtro") or ""

    try:
        cambiar_estado_preparacion(detalle, estado)
    except ValidationError as exc:
        messages.error(request, exc.message)
    else:
        messages.success(request, "Estado del item actualizado.")

    if siguiente == "detalle":
        return redirect("comandas:detalle", pk=detalle.comanda.pk)
    if filtro:
        return redirect(f"{reverse('comandas:cocina')}?estado_item={filtro}")
    return redirect("comandas:cocina")


@require_POST
@roles_requeridos(*ROLES_OPERAR_COMANDAS)
def eliminar_detalle_view(request, pk):
    detalle = get_object_or_404(DetalleComanda.objects.select_related("comanda"), pk=pk)
    comanda_pk = detalle.comanda.pk

    try:
        eliminar_detalle(detalle)
    except ValidationError as exc:
        messages.error(request, exc.message)
    else:
        messages.success(request, "Ítem eliminado correctamente.")

    return redirect("comandas:detalle", pk=comanda_pk)


@require_POST
@roles_requeridos(*ROLES_OPERAR_COMANDAS)
def cerrar_comanda_view(request, pk):
    comanda = get_object_or_404(Comanda, pk=pk)
    medio_pago = request.POST.get("medio_pago") or MovimientoCaja.MedioPago.EFECTIVO

    try:
        cerrar_comanda(comanda, medio_pago=medio_pago)
    except ValidationError as exc:
        messages.error(request, exc.message)
    else:
        messages.success(request, "Comanda cerrada correctamente.")

    return redirect("comandas:detalle", pk=comanda.pk)


@require_POST
@roles_requeridos(*ROLES_ANULAR_COMANDAS)
def anular_comanda_view(request, pk):
    comanda = get_object_or_404(Comanda, pk=pk)

    try:
        anular_comanda(comanda)
    except ValidationError as exc:
        messages.error(request, exc.message)
    else:
        messages.success(request, "Comanda anulada correctamente.")

    return redirect("comandas:detalle", pk=comanda.pk)
