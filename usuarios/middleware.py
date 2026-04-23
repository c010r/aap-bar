from django.shortcuts import redirect


class CambioPasswordObligatorioMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        usuario = getattr(request, "user", None)
        rutas_permitidas = (
            "/perfil/",
            "/perfil/password/",
            "/logout/",
            "/static/",
            "/media/",
        )

        if (
            usuario
            and usuario.is_authenticated
            and usuario.debe_cambiar_password
            and not request.path.startswith(rutas_permitidas)
        ):
            return redirect("usuarios:perfil")

        return self.get_response(request)
