from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from comandas.models import Comanda, DetalleComanda
from mesas.models import Mesa
from productos.models import CategoriaProducto, Producto
from usuarios.models import Usuario

from .services import abrir_comanda


class PanelCocinaTests(TestCase):
    def setUp(self):
        self.supervisor = Usuario.objects.create_user(
            email="supervisor.cocina@example.com",
            password="Prueba12345",
            nombres="Supervisor",
            rol=Usuario.Rol.SUPERVISOR,
        )
        self.cajero = Usuario.objects.create_user(
            email="cajero.cocina@example.com",
            password="Prueba12345",
            nombres="Cajero",
            rol=Usuario.Rol.CAJERO,
        )
        self.mesa = Mesa.objects.create(
            nombre="Patio 1",
            capacidad=4,
            sector="Patio",
            estado=Mesa.Estado.OCUPADA,
        )
        self.categoria = CategoriaProducto.objects.create(nombre="Barra")
        self.producto = Producto.objects.create(
            categoria=self.categoria,
            nombre="Hamburguesa",
            precio=Decimal("450.00"),
            costo=Decimal("200.00"),
            tiempo_estimado_preparacion=20,
        )
        self.comanda = Comanda.objects.create(
            mesa=self.mesa,
            usuario=self.supervisor,
            estado=Comanda.Estado.ABIERTA,
            observaciones="Sin cebolla",
        )
        self.detalle = DetalleComanda.objects.create(
            comanda=self.comanda,
            producto=self.producto,
            cantidad=2,
            precio_unitario=self.producto.precio,
            observaciones="Punto medio",
        )

    def test_panel_cocina_requiere_autenticacion(self):
        respuesta = self.client.get(reverse("comandas:cocina"), HTTP_HOST="localhost")

        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("usuarios:login"), respuesta["Location"])

    def test_panel_cocina_muestra_comandas_abiertas(self):
        self.client.force_login(self.supervisor)

        respuesta = self.client.get(reverse("comandas:cocina"), HTTP_HOST="localhost")

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Cocina y bar")
        self.assertContains(respuesta, "Patio 1")
        self.assertContains(respuesta, "Hamburguesa")
        self.assertContains(respuesta, "Sin cebolla")
        self.assertContains(respuesta, "Punto medio")
        self.assertEqual(respuesta.context["total_comandas"], 1)
        self.assertEqual(respuesta.context["estado_item"], "todos")

    def test_panel_cocina_filtra_por_estado_de_item(self):
        self.detalle.estado_preparacion = DetalleComanda.EstadoPreparacion.LISTO
        self.detalle.save(update_fields=["estado_preparacion"])
        self.client.force_login(self.supervisor)

        respuesta = self.client.get(
            reverse("comandas:cocina"),
            {"estado_item": DetalleComanda.EstadoPreparacion.LISTO},
            HTTP_HOST="localhost",
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(
            respuesta.context["estado_item"],
            DetalleComanda.EstadoPreparacion.LISTO,
        )
        self.assertEqual(respuesta.context["total_comandas"], 1)
        self.assertContains(respuesta, "Hamburguesa")
        self.assertContains(respuesta, "Listo")

    def test_panel_cocina_ignora_filtro_invalido(self):
        self.client.force_login(self.supervisor)

        respuesta = self.client.get(
            reverse("comandas:cocina"),
            {"estado_item": "inexistente"},
            HTTP_HOST="localhost",
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["estado_item"], "todos")

    def test_panel_cocina_muestra_item_demorado(self):
        DetalleComanda.objects.filter(pk=self.detalle.pk).update(
            fecha_creacion=timezone.now() - timedelta(minutes=30),
        )
        self.client.force_login(self.supervisor)

        respuesta = self.client.get(reverse("comandas:cocina"), HTTP_HOST="localhost")

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["total_items_demorados"], 1)
        self.assertContains(respuesta, "Demorado")
        self.assertContains(respuesta, "20 min estimados")

    def test_item_listo_no_cuenta_como_demorado(self):
        DetalleComanda.objects.filter(pk=self.detalle.pk).update(
            estado_preparacion=DetalleComanda.EstadoPreparacion.LISTO,
            fecha_creacion=timezone.now() - timedelta(minutes=30),
        )
        self.client.force_login(self.supervisor)

        respuesta = self.client.get(reverse("comandas:cocina"), HTTP_HOST="localhost")

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["total_items_demorados"], 0)

    def test_cajero_no_puede_ver_panel_cocina(self):
        self.client.force_login(self.cajero)

        respuesta = self.client.get(reverse("comandas:cocina"), HTTP_HOST="localhost")

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], reverse("core:dashboard"))

    def test_cambiar_estado_de_item_desde_cocina(self):
        self.client.force_login(self.supervisor)

        respuesta = self.client.post(
            reverse("comandas:cambiar_estado_detalle", args=[self.detalle.pk]),
            {
                "estado_preparacion": DetalleComanda.EstadoPreparacion.LISTO,
                "filtro": DetalleComanda.EstadoPreparacion.PENDIENTE,
            },
            HTTP_HOST="localhost",
        )

        self.detalle.refresh_from_db()
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(
            respuesta["Location"],
            f"{reverse('comandas:cocina')}?estado_item={DetalleComanda.EstadoPreparacion.PENDIENTE}",
        )
        self.assertEqual(
            self.detalle.estado_preparacion,
            DetalleComanda.EstadoPreparacion.LISTO,
        )

    def test_cambiar_estado_de_item_redirige_al_detalle(self):
        self.client.force_login(self.supervisor)

        respuesta = self.client.post(
            reverse("comandas:cambiar_estado_detalle", args=[self.detalle.pk]),
            {
                "estado_preparacion": DetalleComanda.EstadoPreparacion.PREPARANDO,
                "siguiente": "detalle",
            },
            HTTP_HOST="localhost",
        )

        self.detalle.refresh_from_db()
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(
            respuesta["Location"],
            reverse("comandas:detalle", args=[self.comanda.pk]),
        )
        self.assertEqual(
            self.detalle.estado_preparacion,
            DetalleComanda.EstadoPreparacion.PREPARANDO,
        )

    def test_cajero_no_puede_cambiar_estado_de_item(self):
        self.client.force_login(self.cajero)

        respuesta = self.client.post(
            reverse("comandas:cambiar_estado_detalle", args=[self.detalle.pk]),
            {"estado_preparacion": DetalleComanda.EstadoPreparacion.LISTO},
            HTTP_HOST="localhost",
        )

        self.detalle.refresh_from_db()
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], reverse("core:dashboard"))
        self.assertEqual(
            self.detalle.estado_preparacion,
            DetalleComanda.EstadoPreparacion.PENDIENTE,
        )

    def test_no_permite_dos_comandas_abiertas_en_la_misma_mesa(self):
        with self.assertRaisesMessage(
            ValidationError,
            "La mesa ya tiene una comanda abierta.",
        ):
            abrir_comanda(mesa=self.mesa, usuario=self.supervisor)

        self.assertEqual(
            Comanda.objects.filter(
                mesa=self.mesa,
                estado=Comanda.Estado.ABIERTA,
            ).count(),
            1,
        )

    def test_abrir_comanda_preselecciona_mesa_por_querystring(self):
        mesa_libre = Mesa.objects.create(
            nombre="Patio 2",
            capacidad=4,
            sector="Patio",
            estado=Mesa.Estado.LIBRE,
        )
        self.client.force_login(self.supervisor)

        respuesta = self.client.get(
            reverse("comandas:abrir"),
            {"mesa": mesa_libre.pk},
            HTTP_HOST="localhost",
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["formulario"].initial["mesa"], str(mesa_libre.pk))
        self.assertContains(respuesta, f'value="{mesa_libre.pk}" selected')

    def test_abrir_comanda_no_ofrece_mesa_con_comanda_abierta(self):
        self.client.force_login(self.supervisor)

        respuesta = self.client.get(
            reverse("comandas:abrir"),
            {"mesa": self.mesa.pk},
            HTTP_HOST="localhost",
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn(self.mesa, respuesta.context["formulario"].fields["mesa"].queryset)
