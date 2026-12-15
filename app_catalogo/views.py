from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.models import Group
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .models import Categoria, Producto, Servicio


def es_administrador(usuario):
    return usuario.is_authenticated and (usuario.is_staff or usuario.groups.filter(name="Administrador").exists())


def inicio(request):
    productos = Producto.objects.filter(disponible=True)[:6]
    servicios = Servicio.objects.filter(activo=True)[:3]
    return render(request, "inicio.html", {"productos": productos, "servicios": servicios})


def lista_productos(request):
    productos = Producto.objects.filter(disponible=True)
    categoria_id = request.GET.get("categoria")
    busqueda = request.GET.get("q", "").strip()
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)
    if busqueda:
        productos = productos.filter(Q(nombre__icontains=busqueda) | Q(descripcion__icontains=busqueda))
    return render(request, "catalogo/lista.html", {
        "productos": productos,
        "categorias": Categoria.objects.all(),
    })


def detalle_producto(request, id):
    producto = get_object_or_404(Producto, id=id, disponible=True)
    return render(request, "catalogo/detalle.html", {"producto": producto})


def lista_servicios(request):
    return render(request, "catalogo/servicios.html", {
        "servicios": Servicio.objects.filter(activo=True)
    })


@user_passes_test(es_administrador)
def inicializar(request):
    categorias = [
        ("Alimentos", "Nutrición diaria"),
        ("Juguetes", "Juego y estimulación"),
        ("Belleza", "Cuidado e higiene"),
    ]
    objetos = {}
    for nombre, descripcion in categorias:
        objetos[nombre], _ = Categoria.objects.get_or_create(nombre=nombre, defaults={"descripcion": descripcion})
    Producto.objects.get_or_create(
        nombre="Croquetas premium",
        defaults={"categoria": objetos["Alimentos"], "descripcion": "Alimento completo para adultos.", "precio": "86000", "stock": 12},
    )
    Producto.objects.get_or_create(
        nombre="Cuerda nudo",
        defaults={"categoria": objetos["Juguetes"], "descripcion": "Juguete resistente para juego activo.", "precio": "29000", "stock": 20},
    )
    Producto.objects.get_or_create(
        nombre="Shampoo suave",
        defaults={"categoria": objetos["Belleza"], "descripcion": "Baño delicado para piel sensible.", "precio": "34000", "stock": 15},
    )
    servicios = [
        ("Peluquería", "PELUQUERIA", "Corte, baño y cepillado.", 60, "65000"),
        ("Veterinaria", "VETERINARIA", "Revisión clínica general.", 30, "70000"),
        ("Paseo", "PASEO", "Salida acompañada por zonas seguras.", 45, "38000"),
    ]
    for nombre, tipo, descripcion, duracion, precio in servicios:
        Servicio.objects.get_or_create(
            nombre=nombre,
            defaults={
                "tipo": tipo,
                "descripcion": descripcion,
                "duracion_minutos": duracion,
                "precio": precio,
            },
        )
    Group.objects.get_or_create(name="Administrador")
    Group.objects.get_or_create(name="Cliente")
    messages.success(request, "Datos de ejemplo cargados.")
    return redirect("inicio")
