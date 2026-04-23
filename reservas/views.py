from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from mesas.models import Mesa
from usuarios.decorators import roles_requeridos

from .forms import FormularioReserva
from .models import Reserva


ROLES_VER_RESERVAS = ("administrador", "supervisor", "cajero")
ROLES_GESTION_RESERVAS = ("administrador", "supervisor", "cajero")


def _actualizar_mesa_por_reserva(reserva):
    if not reserva.mesa:
        return

    if (
        reserva.estado == Reserva.Estado.CONFIRMADA
        and reserva.mesa.estado == Mesa.Estado.LIBRE
    ):
        reserva.mesa.estado = Mesa.Estado.RESERVADA
        reserva.mesa.save(update_fields=["estado", "fecha_actualizacion"])

    if reserva.estado == Reserva.Estado.ASISTIO:
        reserva.mesa.estado = Mesa.Estado.OCUPADA
        reserva.mesa.save(update_fields=["estado", "fecha_actualizacion"])

    if (
        reserva.estado in [Reserva.Estado.CANCELADA, Reserva.Estado.NO_ASISTIO]
        and reserva.mesa.estado == Mesa.Estado.RESERVADA
    ):
        reserva.mesa.estado = Mesa.Estado.LIBRE
        reserva.mesa.save(update_fields=["estado", "fecha_actualizacion"])


@roles_requeridos(*ROLES_VER_RESERVAS)
def lista_reservas(request):
    fecha = request.GET.get("fecha", "").strip()
    estado = request.GET.get("estado", "").strip()
    busqueda = request.GET.get("q", "").strip()

    reservas = Reserva.objects.select_related("mesa")

    if fecha:
        reservas = reservas.filter(fecha=fecha)
    else:
        reservas = reservas.filter(fecha=timezone.localdate())

    if estado:
        reservas = reservas.filter(estado=estado)

    if busqueda:
        reservas = reservas.filter(
            Q(nombre_cliente__icontains=busqueda)
            | Q(telefono__icontains=busqueda)
            | Q(mesa__nombre__icontains=busqueda)
        )

    contexto = {
        "reservas": reservas,
        "fecha": fecha or timezone.localdate().isoformat(),
        "estado": estado,
        "busqueda": busqueda,
        "estados": Reserva.Estado.choices,
    }
    return render(request, "reservas/lista.html", contexto)


@roles_requeridos(*ROLES_GESTION_RESERVAS)
def crear_reserva(request):
    formulario = FormularioReserva(request.POST or None)
    if request.method == "POST" and formulario.is_valid():
        reserva = formulario.save()
        _actualizar_mesa_por_reserva(reserva)
        messages.success(request, "Reserva creada correctamente.")
        return redirect("reservas:detalle", pk=reserva.pk)

    return render(
        request,
        "reservas/formulario.html",
        {
            "formulario": formulario,
            "titulo": "Nueva reserva",
            "accion": "Crear reserva",
        },
    )


@roles_requeridos(*ROLES_VER_RESERVAS)
def detalle_reserva(request, pk):
    reserva = get_object_or_404(Reserva.objects.select_related("mesa"), pk=pk)
    return render(request, "reservas/detalle.html", {"reserva": reserva})


@roles_requeridos(*ROLES_GESTION_RESERVAS)
def editar_reserva(request, pk):
    reserva = get_object_or_404(Reserva.objects.select_related("mesa"), pk=pk)
    mesa_anterior = reserva.mesa
    formulario = FormularioReserva(request.POST or None, instance=reserva)

    if request.method == "POST" and formulario.is_valid():
        reserva = formulario.save()
        if (
            mesa_anterior
            and mesa_anterior != reserva.mesa
            and mesa_anterior.estado == Mesa.Estado.RESERVADA
        ):
            mesa_anterior.estado = Mesa.Estado.LIBRE
            mesa_anterior.save(update_fields=["estado", "fecha_actualizacion"])
        _actualizar_mesa_por_reserva(reserva)
        messages.success(request, "Reserva actualizada correctamente.")
        return redirect("reservas:detalle", pk=reserva.pk)

    return render(
        request,
        "reservas/formulario.html",
        {
            "formulario": formulario,
            "reserva": reserva,
            "titulo": "Editar reserva",
            "accion": "Guardar cambios",
        },
    )


@require_POST
@roles_requeridos(*ROLES_GESTION_RESERVAS)
def cambiar_estado_reserva(request, pk, estado):
    reserva = get_object_or_404(Reserva.objects.select_related("mesa"), pk=pk)
    estados_validos = {valor for valor, etiqueta in Reserva.Estado.choices}

    if estado not in estados_validos:
        messages.error(request, "Estado de reserva inválido.")
        return redirect("reservas:detalle", pk=reserva.pk)

    if estado == Reserva.Estado.CONFIRMADA:
        if reserva.mesa and not reserva.mesa.activa:
            messages.error(request, "No se puede confirmar una reserva con mesa inactiva.")
            return redirect("reservas:detalle", pk=reserva.pk)
        if reserva.mesa:
            existe_conflicto = Reserva.objects.filter(
                mesa=reserva.mesa,
                fecha=reserva.fecha,
                hora=reserva.hora,
                estado__in=[Reserva.Estado.PENDIENTE, Reserva.Estado.CONFIRMADA],
            ).exclude(pk=reserva.pk).exists()
            if existe_conflicto:
                messages.error(
                    request,
                    "Ya existe una reserva activa para esa mesa, fecha y hora.",
                )
                return redirect("reservas:detalle", pk=reserva.pk)

    reserva.estado = estado
    reserva.save(update_fields=["estado", "fecha_actualizacion"])
    _actualizar_mesa_por_reserva(reserva)
    messages.success(request, "Estado de reserva actualizado correctamente.")
    siguiente = request.POST.get("siguiente")
    if siguiente and url_has_allowed_host_and_scheme(
        siguiente,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(siguiente)
    return redirect("reservas:detalle", pk=reserva.pk)
