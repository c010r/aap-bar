from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from usuarios.decorators import roles_requeridos

from .forms import FormularioEmpleado
from .models import Empleado


ROLES_GESTION_EMPLEADOS = ("administrador", "supervisor")


@roles_requeridos(*ROLES_GESTION_EMPLEADOS)
def lista_empleados(request):
    busqueda = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "activos")
    cargo = request.GET.get("cargo", "").strip()

    empleados = Empleado.objects.select_related("usuario")

    if busqueda:
        empleados = empleados.filter(
            Q(cedula__icontains=busqueda)
            | Q(nombres__icontains=busqueda)
            | Q(apellidos__icontains=busqueda)
            | Q(email__icontains=busqueda)
            | Q(telefono__icontains=busqueda)
        )

    if estado == "activos":
        empleados = empleados.filter(activo=True)
    elif estado == "inactivos":
        empleados = empleados.filter(activo=False)

    if cargo:
        empleados = empleados.filter(cargo=cargo)

    contexto = {
        "empleados": empleados,
        "busqueda": busqueda,
        "estado": estado,
        "cargo": cargo,
        "cargos": Empleado.Cargo.choices,
    }
    return render(request, "empleados/lista.html", contexto)


@roles_requeridos(*ROLES_GESTION_EMPLEADOS)
def crear_empleado(request):
    formulario = FormularioEmpleado(request.POST or None)
    if request.method == "POST" and formulario.is_valid():
        empleado = formulario.save()
        messages.success(request, "Empleado creado correctamente.")
        return redirect("empleados:detalle", pk=empleado.pk)

    return render(
        request,
        "empleados/formulario.html",
        {
            "formulario": formulario,
            "titulo": "Nuevo empleado",
            "accion": "Crear empleado",
        },
    )


@roles_requeridos(*ROLES_GESTION_EMPLEADOS)
def detalle_empleado(request, pk):
    empleado = get_object_or_404(
        Empleado.objects.select_related("usuario"),
        pk=pk,
    )
    return render(request, "empleados/detalle.html", {"empleado": empleado})


@roles_requeridos(*ROLES_GESTION_EMPLEADOS)
def editar_empleado(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk)
    formulario = FormularioEmpleado(request.POST or None, instance=empleado)

    if request.method == "POST" and formulario.is_valid():
        formulario.save()
        messages.success(request, "Empleado actualizado correctamente.")
        return redirect("empleados:detalle", pk=empleado.pk)

    return render(
        request,
        "empleados/formulario.html",
        {
            "formulario": formulario,
            "empleado": empleado,
            "titulo": "Editar empleado",
            "accion": "Guardar cambios",
        },
    )


@require_POST
@roles_requeridos(*ROLES_GESTION_EMPLEADOS)
def desactivar_empleado(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk)
    empleado.activo = False
    empleado.puede_acceder_al_sistema = False
    empleado.usuario = None
    empleado.save(
        update_fields=[
            "activo",
            "puede_acceder_al_sistema",
            "usuario",
            "fecha_actualizacion",
        ]
    )
    messages.success(request, "Empleado desactivado correctamente.")
    return redirect("empleados:lista")


@require_POST
@roles_requeridos(*ROLES_GESTION_EMPLEADOS)
def activar_empleado(request, pk):
    empleado = get_object_or_404(Empleado, pk=pk)
    empleado.activo = True
    empleado.save(update_fields=["activo", "fecha_actualizacion"])
    messages.success(request, "Empleado reactivado correctamente.")
    return redirect("empleados:detalle", pk=empleado.pk)
