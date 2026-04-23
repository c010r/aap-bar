from django.urls import resolve

from .views import menu_publico


class MenuSubdominioMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        host = request.get_host().split(":")[0].lower()
        rutas_pasantes = (
            request.path.startswith("/static/")
            or request.path.startswith("/media/")
            or request.path.startswith("/favicon")
        )

        if host.startswith("menu.") and not rutas_pasantes:
            try:
                resolve(request.path_info)
            except Exception:
                pass
            return menu_publico(request)

        return self.get_response(request)
