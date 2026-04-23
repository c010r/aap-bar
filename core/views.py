from io import BytesIO

import qrcode
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from caja.models import Caja, MovimientoCaja
from comandas.models import Comanda
from core.forms import FormularioConfiguracionNegocio
from core.models import ConfiguracionNegocio
from empleados.models import Empleado
from mesas.models import Mesa
from productos.models import CategoriaProducto, Producto
from reservas.models import Reserva
from usuarios.decorators import roles_requeridos


def inicio(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    return redirect("usuarios:login")


@login_required
def dashboard(request):
    hoy = timezone.localdate()
    caja_hoy = Caja.objects.filter(fecha=hoy).first()
    ventas_hoy = (
        MovimientoCaja.objects.filter(
            tipo=MovimientoCaja.Tipo.INGRESO,
            fecha_hora__date=hoy,
        ).aggregate(total=Sum("monto"))["total"]
        or 0
    )
    total_comandas_abiertas = Comanda.objects.filter(
        estado=Comanda.Estado.ABIERTA,
    ).count()
    total_reservas_hoy = Reserva.objects.filter(fecha=hoy).count()

    tarjetas = [
        {
            "titulo": "Ventas de hoy",
            "valor": f"$ {ventas_hoy}",
            "icono": "bi-graph-up-arrow",
            "color": "success",
        },
        {
            "titulo": "Comandas abiertas",
            "valor": total_comandas_abiertas,
            "icono": "bi-receipt",
            "color": "primary",
        },
        {
            "titulo": "Reservas de hoy",
            "valor": total_reservas_hoy,
            "icono": "bi-calendar-check",
            "color": "warning",
        },
        {
            "titulo": "Caja del dia",
            "valor": f"$ {caja_hoy.saldo_teorico}" if caja_hoy else "Sin abrir",
            "icono": "bi-cash-stack",
            "color": "info" if caja_hoy else "secondary",
        },
        {
            "titulo": "Mesas activas",
            "valor": Mesa.objects.filter(activa=True).count(),
            "icono": "bi-grid-3x3-gap",
            "color": "dark",
        },
        {
            "titulo": "Productos activos",
            "valor": Producto.objects.filter(activo=True).count(),
            "icono": "bi-menu-button-wide",
            "color": "secondary",
        },
    ]
    comandas_abiertas = (
        Comanda.objects.filter(estado=Comanda.Estado.ABIERTA)
        .select_related("mesa", "usuario")
        .prefetch_related("detalles")
        .order_by("fecha_apertura")[:6]
    )
    reservas_proximas = (
        Reserva.objects.filter(fecha=hoy)
        .exclude(estado__in=[Reserva.Estado.CANCELADA, Reserva.Estado.NO_ASISTIO])
        .select_related("mesa")
        .order_by("hora", "nombre_cliente")[:6]
    )
    conteo_mesas = dict(
        Mesa.objects.filter(activa=True)
        .values("estado")
        .annotate(cantidad=Count("id"))
        .values_list("estado", "cantidad")
    )
    estados_mesas = [
        {
            "estado": estado,
            "etiqueta": etiqueta,
            "cantidad": conteo_mesas.get(estado, 0),
        }
        for estado, etiqueta in Mesa.Estado.choices
        if estado != Mesa.Estado.INACTIVA
    ]
    movimientos_recientes = (
        MovimientoCaja.objects.filter(fecha_hora__date=hoy)
        .select_related("usuario", "comanda")
        .order_by("-fecha_hora")[:6]
    )

    return render(
        request,
        "core/dashboard.html",
        {
            "hoy": hoy,
            "tarjetas": tarjetas,
            "caja_hoy": caja_hoy,
            "comandas_abiertas": comandas_abiertas,
            "reservas_proximas": reservas_proximas,
            "estados_mesas": estados_mesas,
            "movimientos_recientes": movimientos_recientes,
            "total_empleados_activos": Empleado.objects.filter(activo=True).count(),
        },
    )


@login_required
def modulo_en_desarrollo(request, modulo):
    return render(
        request,
        "core/modulo_en_desarrollo.html",
        {"modulo": modulo},
    )


@roles_requeridos("administrador", "supervisor")
def configuracion_negocio(request):
    configuracion = ConfiguracionNegocio.obtener()
    formulario = FormularioConfiguracionNegocio(
        request.POST or None,
        instance=configuracion,
    )

    if request.method == "POST" and formulario.is_valid():
        formulario.save()
        messages.success(request, "Configuracion del negocio actualizada correctamente.")
        return redirect("core:configuracion")

    return render(
        request,
        "core/configuracion.html",
        {"formulario": formulario, "configuracion": configuracion},
    )


@roles_requeridos("administrador", "supervisor")
def qr_menu_publico(request):
    configuracion = ConfiguracionNegocio.obtener()
    url = configuracion.url_menu_publico or request.build_absolute_uri("/")

    imagen = qrcode.make(url)
    buffer = BytesIO()
    imagen.save(buffer, format="PNG")
    buffer.seek(0)

    respuesta = HttpResponse(buffer.getvalue(), content_type="image/png")
    respuesta["Cache-Control"] = "no-store"
    return respuesta


def menu_publico(request):
    configuracion = ConfiguracionNegocio.obtener()
    mesa = None
    mesa_id = request.GET.get("mesa")
    if mesa_id:
        mesa = Mesa.objects.filter(pk=mesa_id, activa=True).first()

    if not configuracion.menu_publico_activo:
        return render(
            request,
            "core/menu_publico.html",
            {
                "configuracion": configuracion,
                "mesa": mesa,
                "categorias": [],
                "productos": [],
                "menu_inactivo": True,
            },
        )

    categorias = (
        CategoriaProducto.objects.filter(
            activo=True,
            productos__activo=True,
            productos__disponible=True,
        )
        .prefetch_related("productos")
        .distinct()
        .order_by("nombre")
    )
    productos = (
        Producto.objects.filter(
            activo=True,
            disponible=True,
            categoria__activo=True,
        )
        .select_related("categoria")
        .order_by("categoria__nombre", "nombre")
    )
    productos_por_categoria = {}
    for producto in productos:
        productos_por_categoria.setdefault(producto.categoria_id, []).append(producto)

    return render(
        request,
        "core/menu_publico.html",
        {
            "configuracion": configuracion,
            "mesa": mesa,
            "categorias": categorias,
            "productos_por_categoria": productos_por_categoria,
            "productos": productos,
        },
    )
