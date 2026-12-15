from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Categoria, Producto, Servicio


class CatalogoTests(TestCase):
    def setUp(self):
        categoria = Categoria.objects.create(nombre="Juguetes")
        self.producto = Producto.objects.create(
            categoria=categoria,
            nombre="Pelota azul",
            descripcion="Ideal para jugar",
            precio="25000",
            stock=5,
        )
        self.servicio = Servicio.objects.create(
            nombre="Paseo",
            tipo="PASEO",
            descripcion="Salida acompañada",
            duracion_minutos=45,
            precio="38000",
        )

    def test_inicio_responde_ok(self):
        respuesta = self.client.get(reverse("inicio"))
        self.assertEqual(respuesta.status_code, 200)

    def test_busqueda_encuentra_producto(self):
        respuesta = self.client.get(reverse("lista_productos"), {"q": "Pelota"})
        self.assertContains(respuesta, "Pelota azul")

    def test_categoria_filtra_productos(self):
        otra_categoria = Categoria.objects.create(nombre="Alimentos")
        Producto.objects.create(
            categoria=otra_categoria,
            nombre="Croquetas adultas",
            descripcion="Alimento completo",
            precio="40000",
            stock=8,
        )
        respuesta = self.client.get(
            reverse("lista_productos"),
            {"categoria": self.producto.categoria_id},
        )
        self.assertContains(respuesta, "Pelota azul")
        self.assertNotContains(respuesta, "Croquetas adultas")

    def test_detalle_producto_existente_responde_ok(self):
        respuesta = self.client.get(reverse("detalle_producto", args=[self.producto.id]))
        self.assertEqual(respuesta.status_code, 200)

    def test_detalle_producto_no_disponible_responde_404(self):
        self.producto.disponible = False
        self.producto.save()
        respuesta = self.client.get(reverse("detalle_producto", args=[self.producto.id]))
        self.assertEqual(respuesta.status_code, 404)

    def test_servicios_se_muestran(self):
        respuesta = self.client.get(reverse("lista_servicios"))
        self.assertContains(respuesta, "Paseo")

    def test_detalle_muestra_aviso_de_stock_bajo(self):
        self.producto.stock = 3
        self.producto.save()
        respuesta = self.client.get(reverse("detalle_producto", args=[self.producto.id]))
        self.assertContains(respuesta, "Quedan pocas unidades")

    def test_base_de_datos_rechaza_precios_negativos(self):
        for modelo, objeto in (
            (Producto, self.producto),
            (Servicio, self.servicio),
        ):
            with self.subTest(modelo=modelo.__name__):
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        modelo.objects.filter(pk=objeto.pk).update(precio=-1)
