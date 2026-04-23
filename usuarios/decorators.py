from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def roles_requeridos(*roles):
    def decorador(vista):
        @wraps(vista)
        @login_required
        def envoltura(request, *args, **kwargs):
            if request.user.rol in roles or request.user.rol == "administrador":
                return vista(request, *args, **kwargs)
            messages.error(request, "No tenés permisos para acceder a este módulo.")
            return redirect("core:dashboard")

        return envoltura

    return decorador
