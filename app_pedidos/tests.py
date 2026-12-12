from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from app_catalogo.models import Categoria, Producto
from .models import Pedido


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

    def test_agregar_producto_usa_sesion(self):
        respuesta = self.client.post(
            reverse("agregar_al_carrito", args=[self.producto.id]),
            {"cantidad": 2},
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(self.client.session["carrito"][str(self.producto.id)], 2)

    def test_agregar_producto_rechaza_cantidad_mayor_al_stock(self):
        self.client.post(
            reverse("agregar_al_carrito", args=[self.producto.id]),
            {"cantidad": 11},
        )
        self.assertNotIn(str(self.producto.id), self.client.session.get("carrito", {}))

    def test_actualizar_cantidad_cero_quita_producto(self):
        session = self.client.session
        session["carrito"] = {str(self.producto.id): 2}
        session.save()
        self.client.post(
            reverse("actualizar_carrito", args=[self.producto.id]),
            {"cantidad": 0},
        )
        self.assertNotIn(str(self.producto.id), self.client.session.get("carrito", {}))

    def test_confirmar_exige_sesion(self):
        respuesta = self.client.get(reverse("confirmar_pedido"))
        self.assertEqual(respuesta.status_code, 302)

    def test_confirmar_pedido_requiere_direccion_y_telefono(self):
        usuario = User.objects.create_user("comprador", "comprador@test.com", "Mascotas123")
        self.client.force_login(usuario)
        session = self.client.session
        session["carrito"] = {str(self.producto.id): 2}
        session.save()
        respuesta = self.client.post(
            reverse("confirmar_pedido"),
            {"direccion": "Calle 10 # 20-30"},
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Pedido.objects.count(), 0)
        self.assertEqual(self.client.session["carrito"][str(self.producto.id)], 2)
