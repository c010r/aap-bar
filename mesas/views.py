from io import BytesIO

import qrcode
from django.http import HttpResponse
from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from usuarios.decorators import roles_requeridos
from core.models import ConfiguracionNegocio

from .forms import FormularioCambioEstadoMesa, FormularioMesa
from .models import Mesa


ROLES_VER_MESAS = ("administrador", "supervisor", "cajero", "mozo")
ROLES_GESTION_MESAS = ("administrador", "supervisor")
ROLES_OPERAR_MESAS = ("administrador", "supervisor", "cajero", "mozo")


@roles_requeridos(*ROLES_VER_MESAS)
def lista_mesas(request):
    estado = request.GET.get("estado", "").strip()
    sector = request.GET.get("sector", "").strip()

    mesas = Mesa.objects.all()

    if estado:
        mesas = mesas.filter(estado=estado)
    if sector:
        mesas = mesas.filter(sector__iexact=sector)

    resumen = Mesa.objects.values("estado").annotate(total=Count("id"))

    contexto = {
        "mesas": mesas,
        "estado": estado,
        "sector": sector,
        "sectores": Mesa.objects.exclude(sector="").values_list(
            "sector",
            flat=True,
        ).distinct(),
        "estados": Mesa.Estado.choices,
        "resumen": {fila["estado"]: fila["total"] for fila in resumen},
    }
    return render(request, "mesas/lista.html", contexto)


@roles_requeridos(*ROLES_GESTION_MESAS)
def crear_mesa(request):
    formulario = FormularioMesa(request.POST or None)
    if request.method == "POST" and formulario.is_valid():
        mesa = formulario.save()
        messages.success(request, "Mesa creada correctamente.")
        return redirect("mesas:detalle", pk=mesa.pk)

    return render(
        request,
        "mesas/formulario.html",
        {
            "formulario": formulario,
            "titulo": "Nueva mesa",
            "accion": "Crear mesa",
        },
    )


@roles_requeridos(*ROLES_VER_MESAS)
def detalle_mesa(request, pk):
    mesa = get_object_or_404(Mesa, pk=pk)
    configuracion = ConfiguracionNegocio.obtener()
    formulario_estado = FormularioCambioEstadoMesa(mesa, initial={"estado": mesa.estado})
    reservas = mesa.reservas.order_by("-fecha", "-hora")[:8]
    return render(
        request,
        "mesas/detalle.html",
        {
            "mesa": mesa,
            "url_menu_mesa": mesa.url_menu_publico(configuracion.url_menu_publico),
            "formulario_estado": formulario_estado,
            "reservas": reservas,
        },
    )


@roles_requeridos(*ROLES_VER_MESAS)
def qr_menu_mesa(request, pk):
    mesa = get_object_or_404(Mesa, pk=pk)
    configuracion = ConfiguracionNegocio.obtener()
    url = mesa.url_menu_publico(configuracion.url_menu_publico)

    imagen = qrcode.make(url)
    buffer = BytesIO()
    imagen.save(buffer, format="PNG")
    buffer.seek(0)

    respuesta = HttpResponse(buffer.getvalue(), content_type="image/png")
    respuesta["Cache-Control"] = "no-store"
    return respuesta


@roles_requeridos(*ROLES_GESTION_MESAS)
def editar_mesa(request, pk):
    mesa = get_object_or_404(Mesa, pk=pk)
    formulario = FormularioMesa(request.POST or None, instance=mesa)

    if request.method == "POST" and formulario.is_valid():
        formulario.save()
        messages.success(request, "Mesa actualizada correctamente.")
        return redirect("mesas:detalle", pk=mesa.pk)

    return render(
        request,
        "mesas/formulario.html",
        {
            "formulario": formulario,
            "mesa": mesa,
            "titulo": "Editar mesa",
            "accion": "Guardar cambios",
        },
    )


@require_POST
@roles_requeridos(*ROLES_OPERAR_MESAS)
def cambiar_estado_mesa(request, pk):
    mesa = get_object_or_404(Mesa, pk=pk)
    formulario = FormularioCambioEstadoMesa(mesa, request.POST)

    if formulario.is_valid():
        nuevo_estado = formulario.cleaned_data["estado"]
        if (
            nuevo_estado == Mesa.Estado.INACTIVA
            and request.user.rol not in ROLES_GESTION_MESAS
        ):
            messages.error(request, "No tenés permisos para desactivar mesas.")
            return redirect("mesas:detalle", pk=mesa.pk)

        mesa.estado = nuevo_estado
        mesa.activa = mesa.estado != Mesa.Estado.INACTIVA
        mesa.save(update_fields=["estado", "activa", "fecha_actualizacion"])
        messages.success(request, "Estado de mesa actualizado correctamente.")
    else:
        messages.error(request, formulario.errors.as_text())

    siguiente = request.POST.get("siguiente")
    if siguiente and url_has_allowed_host_and_scheme(
        siguiente,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(siguiente)
    return redirect("mesas:detalle", pk=mesa.pk)


@require_POST
@roles_requeridos(*ROLES_GESTION_MESAS)
def desactivar_mesa(request, pk):
    mesa = get_object_or_404(Mesa, pk=pk)
    mesa.activa = False
    mesa.estado = Mesa.Estado.INACTIVA
    mesa.save(update_fields=["activa", "estado", "fecha_actualizacion"])
    messages.success(request, "Mesa desactivada correctamente.")
    return redirect("mesas:lista")


@require_POST
@roles_requeridos(*ROLES_GESTION_MESAS)
def activar_mesa(request, pk):
    mesa = get_object_or_404(Mesa, pk=pk)
    mesa.activa = True
    mesa.estado = Mesa.Estado.LIBRE
    mesa.save(update_fields=["activa", "estado", "fecha_actualizacion"])
    messages.success(request, "Mesa reactivada correctamente.")
    return redirect("mesas:detalle", pk=mesa.pk)
