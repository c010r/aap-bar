from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from usuarios.decorators import roles_requeridos

from .forms import FormularioCategoriaProducto, FormularioProducto
from .models import CategoriaProducto, Producto


ROLES_VER_PRODUCTOS = ("administrador", "supervisor", "cajero")
ROLES_GESTION_PRODUCTOS = ("administrador", "supervisor")


@roles_requeridos(*ROLES_VER_PRODUCTOS)
def lista_productos(request):
    busqueda = request.GET.get("q", "").strip()
    categoria_id = request.GET.get("categoria", "").strip()
    disponibilidad = request.GET.get("disponibilidad", "disponibles")
    estado = request.GET.get("estado", "activos")

    productos = Producto.objects.select_related("categoria")

    if busqueda:
        productos = productos.filter(
            Q(nombre__icontains=busqueda)
            | Q(descripcion__icontains=busqueda)
            | Q(categoria__nombre__icontains=busqueda)
        )

    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)

    if disponibilidad == "disponibles":
        productos = productos.filter(disponible=True)
    elif disponibilidad == "no_disponibles":
        productos = productos.filter(disponible=False)

    if estado == "activos":
        productos = productos.filter(activo=True)
    elif estado == "inactivos":
        productos = productos.filter(activo=False)

    contexto = {
        "productos": productos,
        "categorias": CategoriaProducto.objects.filter(activo=True),
        "busqueda": busqueda,
        "categoria_id": categoria_id,
        "disponibilidad": disponibilidad,
        "estado": estado,
    }
    return render(request, "productos/lista.html", contexto)


@roles_requeridos(*ROLES_GESTION_PRODUCTOS)
def crear_producto(request):
    formulario = FormularioProducto(request.POST or None, request.FILES or None)
    if request.method == "POST" and formulario.is_valid():
        producto = formulario.save()
        messages.success(request, "Producto creado correctamente.")
        return redirect("productos:detalle", pk=producto.pk)

    return render(
        request,
        "productos/formulario_producto.html",
        {
            "formulario": formulario,
            "titulo": "Nuevo producto",
            "accion": "Crear producto",
        },
    )


@roles_requeridos(*ROLES_VER_PRODUCTOS)
def detalle_producto(request, pk):
    producto = get_object_or_404(Producto.objects.select_related("categoria"), pk=pk)
    return render(request, "productos/detalle.html", {"producto": producto})


@roles_requeridos(*ROLES_GESTION_PRODUCTOS)
def editar_producto(request, pk):
    producto = get_object_or_404(Producto, pk=pk)
    formulario = FormularioProducto(
        request.POST or None,
        request.FILES or None,
        instance=producto,
    )

    if request.method == "POST" and formulario.is_valid():
        formulario.save()
        messages.success(request, "Producto actualizado correctamente.")
        return redirect("productos:detalle", pk=producto.pk)

    return render(
        request,
        "productos/formulario_producto.html",
        {
            "formulario": formulario,
            "producto": producto,
            "titulo": "Editar producto",
            "accion": "Guardar cambios",
        },
    )


@require_POST
@roles_requeridos(*ROLES_GESTION_PRODUCTOS)
def desactivar_producto(request, pk):
    producto = get_object_or_404(Producto, pk=pk)
    producto.activo = False
    producto.disponible = False
    producto.save(update_fields=["activo", "disponible", "fecha_actualizacion"])
    messages.success(request, "Producto dado de baja correctamente.")
    return redirect("productos:lista")


@require_POST
@roles_requeridos(*ROLES_GESTION_PRODUCTOS)
def activar_producto(request, pk):
    producto = get_object_or_404(Producto.objects.select_related("categoria"), pk=pk)
    if not producto.categoria.activo:
        messages.error(
            request,
            "No se puede activar un producto cuya categoría está inactiva.",
        )
        return redirect("productos:detalle", pk=producto.pk)

    producto.activo = True
    producto.save(update_fields=["activo", "fecha_actualizacion"])
    messages.success(request, "Producto reactivado correctamente.")
    return redirect("productos:detalle", pk=producto.pk)


@roles_requeridos(*ROLES_VER_PRODUCTOS)
def lista_categorias(request):
    busqueda = request.GET.get("q", "").strip()
    estado = request.GET.get("estado", "activas")

    categorias = CategoriaProducto.objects.annotate(
        cantidad_productos=Count("productos")
    )

    if busqueda:
        categorias = categorias.filter(
            Q(nombre__icontains=busqueda) | Q(descripcion__icontains=busqueda)
        )

    if estado == "activas":
        categorias = categorias.filter(activo=True)
    elif estado == "inactivas":
        categorias = categorias.filter(activo=False)

    return render(
        request,
        "productos/categorias_lista.html",
        {
            "categorias": categorias,
            "busqueda": busqueda,
            "estado": estado,
        },
    )


@roles_requeridos(*ROLES_GESTION_PRODUCTOS)
def crear_categoria(request):
    formulario = FormularioCategoriaProducto(request.POST or None)
    if request.method == "POST" and formulario.is_valid():
        categoria = formulario.save()
        messages.success(request, "Categoría creada correctamente.")
        return redirect("productos:categorias")

    return render(
        request,
        "productos/formulario_categoria.html",
        {
            "formulario": formulario,
            "titulo": "Nueva categoría",
            "accion": "Crear categoría",
        },
    )


@roles_requeridos(*ROLES_GESTION_PRODUCTOS)
def editar_categoria(request, pk):
    categoria = get_object_or_404(CategoriaProducto, pk=pk)
    formulario = FormularioCategoriaProducto(request.POST or None, instance=categoria)

    if request.method == "POST" and formulario.is_valid():
        formulario.save()
        messages.success(request, "Categoría actualizada correctamente.")
        return redirect("productos:categorias")

    return render(
        request,
        "productos/formulario_categoria.html",
        {
            "formulario": formulario,
            "categoria": categoria,
            "titulo": "Editar categoría",
            "accion": "Guardar cambios",
        },
    )


@require_POST
@roles_requeridos(*ROLES_GESTION_PRODUCTOS)
def desactivar_categoria(request, pk):
    categoria = get_object_or_404(CategoriaProducto, pk=pk)
    categoria.activo = False
    categoria.productos.update(disponible=False, activo=False)
    categoria.save(update_fields=["activo", "fecha_actualizacion"])
    messages.success(
        request,
        "Categoría dada de baja correctamente. Sus productos quedaron inactivos.",
    )
    return redirect("productos:categorias")


@require_POST
@roles_requeridos(*ROLES_GESTION_PRODUCTOS)
def activar_categoria(request, pk):
    categoria = get_object_or_404(CategoriaProducto, pk=pk)
    categoria.activo = True
    categoria.save(update_fields=["activo", "fecha_actualizacion"])
    messages.success(request, "Categoría reactivada correctamente.")
    return redirect("productos:categorias")
