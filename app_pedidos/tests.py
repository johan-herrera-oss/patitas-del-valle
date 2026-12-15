from decimal import Decimal

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from app_catalogo.models import Categoria, Producto
from .models import DetallePedido, Pedido


class CarritoTests(TestCase):
    def setUp(self):
        categoria = Categoria.objects.create(nombre="Alimentos")
        self.producto = Producto.objects.create(
            categoria=categoria,
            nombre="Croquetas",
            descripcion="Alimento completo",
            precio="40000",
            stock=10,
        )
        self.usuario = User.objects.create_user(
            "comprador",
            "comprador@test.com",
            "Mascotas123",
        )

    def agregar(self, cantidad):
        return self.client.post(
            reverse("agregar_al_carrito", args=[self.producto.id]),
            {"cantidad": cantidad},
        )

    def test_agregar_producto_usa_sesion(self):
        respuesta = self.agregar("2")
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(self.client.session["carrito"][str(self.producto.id)], 2)

    def test_cantidad_no_valida_no_se_agrega_al_carrito(self):
        for cantidad in ("abc", "0", "-2"):
            with self.subTest(cantidad=cantidad):
                self.agregar(cantidad)
                self.assertNotIn(str(self.producto.id), self.client.session.get("carrito", {}))

    def test_agregar_producto_rechaza_cantidad_mayor_al_stock(self):
        self.agregar("11")
        self.assertNotIn(str(self.producto.id), self.client.session.get("carrito", {}))

    def test_actualizar_cantidad_cero_quita_producto_y_negativa_se_rechaza(self):
        session = self.client.session
        session["carrito"] = {str(self.producto.id): 2}
        session.save()

        self.client.post(
            reverse("actualizar_carrito", args=[self.producto.id]),
            {"cantidad": "-1"},
        )
        self.assertEqual(self.client.session["carrito"][str(self.producto.id)], 2)

        self.client.post(
            reverse("actualizar_carrito", args=[self.producto.id]),
            {"cantidad": "0"},
        )
        self.assertNotIn(str(self.producto.id), self.client.session.get("carrito", {}))

    def test_confirmar_exige_sesion(self):
        respuesta = self.client.get(reverse("confirmar_pedido"))
        self.assertEqual(respuesta.status_code, 302)

    def test_confirmar_pedido_requiere_direccion_y_metodo_de_pago(self):
        self.client.force_login(self.usuario)
        session = self.client.session
        session["carrito"] = {str(self.producto.id): 2}
        session.save()

        respuesta = self.client.post(
            reverse("confirmar_pedido"),
            {"direccion_entrega": "Calle 10 # 20-30"},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Este campo es obligatorio.")
        self.assertEqual(Pedido.objects.count(), 0)
        self.assertEqual(self.client.session["carrito"][str(self.producto.id)], 2)

    def test_confirmar_pedido_guarda_snapshot_total_y_actualiza_stock(self):
        self.client.force_login(self.usuario)
        self.agregar("2")

        respuesta = self.client.post(
            reverse("confirmar_pedido"),
            {
                "direccion_entrega": "Carrera 10 # 20-30",
                "metodo_pago": "TRANSFERENCIA",
                "notas": "Portería",
            },
        )

        pedido = Pedido.objects.get()
        detalle = pedido.detalles.get()
        self.assertRedirects(respuesta, reverse("detalle_pedido", args=[pedido.id]))
        self.assertEqual(pedido.cliente, self.usuario)
        self.assertEqual(pedido.total, Decimal("80000"))
        self.assertEqual(pedido.metodo_pago, "TRANSFERENCIA")
        self.assertEqual(pedido.notas, "Portería")
        self.assertEqual(detalle.nombre_producto, "Croquetas")
        self.assertEqual(detalle.precio_unitario, Decimal("40000"))
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 8)
        self.assertEqual(self.client.session["carrito"], {})

    def test_checkout_rechaza_direccion_vacia_y_pago_invalido(self):
        self.client.force_login(self.usuario)
        self.agregar("1")

        respuesta = self.client.post(
            reverse("confirmar_pedido"),
            {"direccion_entrega": "", "metodo_pago": "BITCOIN", "notas": ""},
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Este campo es obligatorio.")
        self.assertContains(respuesta, "Escoja una opción válida.")
        self.assertFalse(Pedido.objects.exists())
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 10)

    def test_checkout_rechaza_total_inferior_al_minimo(self):
        self.client.force_login(self.usuario)
        self.producto.precio = Decimal("10000")
        self.producto.save()
        self.agregar("1")

        respuesta = self.client.post(
            reverse("confirmar_pedido"),
            {
                "direccion_entrega": "Carrera 10 # 20-30",
                "metodo_pago": "CONTRAENTREGA",
                "notas": "",
            },
        )

        self.assertContains(respuesta, "valor mínimo")
        self.assertFalse(Pedido.objects.exists())
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 10)

    def test_checkout_no_crea_pedido_si_cambia_el_stock(self):
        self.client.force_login(self.usuario)
        self.agregar("2")
        self.producto.stock = 1
        self.producto.save()

        respuesta = self.client.post(
            reverse("confirmar_pedido"),
            {
                "direccion_entrega": "Carrera 10 # 20-30",
                "metodo_pago": "CONTRAENTREGA",
                "notas": "",
            },
        )

        self.assertContains(respuesta, "Solo quedan 1 unidad")
        self.assertFalse(Pedido.objects.exists())
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 1)

    def test_cliente_no_puede_ver_pedido_ajeno(self):
        otro = User.objects.create_user("otra", password="Mascotas123")
        pedido = Pedido.objects.create(
            cliente=otro,
            direccion_entrega="Calle 1",
            total=Decimal("40000"),
        )
        self.client.force_login(self.usuario)

        respuesta = self.client.get(reverse("detalle_pedido", args=[pedido.id]))

        self.assertEqual(respuesta.status_code, 404)

    def test_base_de_datos_rechaza_precio_o_cantidad_invalidos(self):
        pedido = Pedido.objects.create(
            cliente=self.usuario,
            direccion_entrega="Calle 1",
        )
        for campo, valor in (("precio_unitario", -1), ("cantidad", 0)):
            with self.subTest(campo=campo):
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        DetallePedido.objects.create(
                            pedido=pedido,
                            producto=self.producto,
                            nombre_producto=self.producto.nombre,
                            cantidad=valor if campo == "cantidad" else 1,
                            precio_unitario=valor if campo == "precio_unitario" else 0,
                        )
