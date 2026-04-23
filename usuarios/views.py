from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .decorators import roles_requeridos
from .forms import (
    FormularioCambioPasswordUsuario,
    FormularioCambioPasswordPropio,
    FormularioLogin,
    FormularioPerfilUsuario,
    FormularioUsuario,
)
from .models import Usuario


def login_view(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")

    formulario = FormularioLogin(request=request, data=request.POST or None)
    if request.method == "POST" and formulario.is_valid():
        login(request, formulario.get_user())
        messages.success(request, "Inicio de sesión correcto.")
        return redirect("core:dashboard")

    return render(
        request,
        "usuarios/login.html",
        {"formulario": formulario},
    )


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "Sesión cerrada correctamente.")
    return redirect("usuarios:login")


@login_required
def perfil_usuario(request):
    formulario = FormularioPerfilUsuario(request.POST or None, instance=request.user)

    if request.method == "POST" and formulario.is_valid():
        formulario.save()
        messages.success(request, "Perfil actualizado correctamente.")
        return redirect("usuarios:perfil")

    return render(
        request,
        "usuarios/perfil.html",
        {
            "formulario": formulario,
            "formulario_password": FormularioCambioPasswordPropio(request.user),
        },
    )


@require_POST
@login_required
def cambiar_password_propio(request):
    formulario = FormularioCambioPasswordPropio(request.user, request.POST)

    if formulario.is_valid():
        request.user.set_password(formulario.cleaned_data["password_nueva"])
        request.user.debe_cambiar_password = False
        request.user.save(
            update_fields=[
                "password",
                "debe_cambiar_password",
                "fecha_actualizacion",
            ]
        )
        update_session_auth_hash(request, request.user)
        messages.success(request, "Contraseña actualizada correctamente.")
    else:
        for campo, errores in formulario.errors.items():
            for error in errores:
                messages.error(request, error)

    return redirect("usuarios:perfil")


@roles_requeridos("administrador", "supervisor")
def lista_usuarios(request):
    busqueda = request.GET.get("q", "").strip()
    rol = request.GET.get("rol", "").strip()
    estado = request.GET.get("estado", "activos")

    usuarios = Usuario.objects.all()

    if busqueda:
        usuarios = usuarios.filter(
            Q(email__icontains=busqueda)
            | Q(nombres__icontains=busqueda)
            | Q(apellidos__icontains=busqueda)
            | Q(telefono__icontains=busqueda)
        )
    if rol:
        usuarios = usuarios.filter(rol=rol)
    if estado == "activos":
        usuarios = usuarios.filter(activo=True)
    elif estado == "inactivos":
        usuarios = usuarios.filter(activo=False)

    return render(
        request,
        "usuarios/lista.html",
        {
            "usuarios": usuarios,
            "busqueda": busqueda,
            "rol": rol,
            "estado": estado,
            "roles": Usuario.Rol.choices,
        },
    )


@roles_requeridos("administrador", "supervisor")
def crear_usuario(request):
    formulario = FormularioUsuario(request.POST or None)
    if request.method == "POST" and formulario.is_valid():
        usuario = formulario.save()
        messages.success(request, "Usuario creado correctamente.")
        return redirect("usuarios:detalle", pk=usuario.pk)

    return render(
        request,
        "usuarios/formulario.html",
        {
            "formulario": formulario,
            "titulo": "Nuevo usuario",
            "accion": "Crear usuario",
        },
    )


@roles_requeridos("administrador", "supervisor")
def detalle_usuario(request, pk):
    usuario_objetivo = get_object_or_404(Usuario, pk=pk)
    formulario_password = FormularioCambioPasswordUsuario()
    return render(
        request,
        "usuarios/detalle.html",
        {
            "usuario_objetivo": usuario_objetivo,
            "formulario_password": formulario_password,
        },
    )


@roles_requeridos("administrador", "supervisor")
def editar_usuario(request, pk):
    usuario_objetivo = get_object_or_404(Usuario, pk=pk)
    formulario = FormularioUsuario(request.POST or None, instance=usuario_objetivo)

    if request.method == "POST" and formulario.is_valid():
        if usuario_objetivo == request.user and not formulario.cleaned_data["activo"]:
            formulario.add_error("activo", "No podés desactivar tu propio usuario.")
        else:
            formulario.save()
            messages.success(request, "Usuario actualizado correctamente.")
            return redirect("usuarios:detalle", pk=usuario_objetivo.pk)

    return render(
        request,
        "usuarios/formulario.html",
        {
            "formulario": formulario,
            "usuario_objetivo": usuario_objetivo,
            "titulo": "Editar usuario",
            "accion": "Guardar cambios",
        },
    )


@require_POST
@roles_requeridos("administrador", "supervisor")
def cambiar_password_usuario(request, pk):
    usuario_objetivo = get_object_or_404(Usuario, pk=pk)
    formulario = FormularioCambioPasswordUsuario(request.POST)

    if formulario.is_valid():
        usuario_objetivo.set_password(formulario.cleaned_data["password"])
        usuario_objetivo.debe_cambiar_password = formulario.cleaned_data[
            "debe_cambiar_password"
        ]
        usuario_objetivo.save(
            update_fields=[
                "password",
                "debe_cambiar_password",
                "fecha_actualizacion",
            ]
        )
        messages.success(request, "Contraseña actualizada correctamente.")
    else:
        messages.error(request, "Revisá la contraseña ingresada.")

    return redirect("usuarios:detalle", pk=usuario_objetivo.pk)


@require_POST
@roles_requeridos("administrador", "supervisor")
def cambiar_estado_usuario(request, pk):
    usuario_objetivo = get_object_or_404(Usuario, pk=pk)
    if usuario_objetivo == request.user:
        messages.error(request, "No podés cambiar el estado de tu propio usuario.")
        return redirect("usuarios:detalle", pk=usuario_objetivo.pk)

    usuario_objetivo.activo = not usuario_objetivo.activo
    usuario_objetivo.save(update_fields=["activo", "fecha_actualizacion"])
    messages.success(request, "Estado del usuario actualizado correctamente.")
    return redirect("usuarios:detalle", pk=usuario_objetivo.pk)
