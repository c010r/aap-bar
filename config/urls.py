"""Rutas principales del sistema."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.urls import include, path


urlpatterns = [
    path("", include("core.urls")),
    path("", include("usuarios.urls")),
    path("empleados/", include("empleados.urls")),
    path("productos/", include("productos.urls")),
    path("mesas/", include("mesas.urls")),
    path("reservas/", include("reservas.urls")),
    path("comandas/", include("comandas.urls")),
    path("caja/", include("caja.urls")),
    path("reportes/", include("reportes.urls")),
]

if settings.DEBUG:
    urlpatterns += staticfiles_urlpatterns()
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
