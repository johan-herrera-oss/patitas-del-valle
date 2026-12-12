from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from app_catalogo.models import Producto

from .carrito import agregar, detallar, fijar, quitar, vaciar
from .models import DetallePedido, Pedido


def ver_carrito(request):
    productos, total = detallar(request)
    return render(request, "pedidos/carrito.html", {"items": productos, "total": total})


@require_POST
def agregar_al_carrito(request, id):
    producto = get_object_or_404(Producto, id=id, disponible=True)
    try:
        cantidad = int(request.POST.get("cantidad", 1))
    except (TypeError, ValueError):
        cantidad = 1
    cantidad = max(1, cantidad)
    actual = request.session.get("carrito", {}).get(str(id), 0)
    if cantidad + int(actual) > producto.stock:
        messages.error(request, "No hay suficiente inventario disponible.")
    else:
        agregar(request, id, cantidad)
        messages.success(request, f"{producto.nombre} se agregó al carrito.")
    return redirect("ver_carrito")


@require_POST
def actualizar_carrito(request, id):
    producto = get_object_or_404(Producto, id=id, disponible=True)
    try:
        cantidad = int(request.POST.get("cantidad", 1))
    except (TypeError, ValueError):
        cantidad = 1
    if cantidad > producto.stock:
        messages.error(request, "La cantidad supera el stock disponible.")
    else:
        fijar(request, id, cantidad)
    return redirect("ver_carrito")


@require_POST
def quitar_del_carrito(request, id):
    quitar(request, id)
    return redirect("ver_carrito")


@require_POST
def vaciar_carrito(request):
    vaciar(request)
    messages.success(request, "El carrito quedó vacío.")
    return redirect("ver_carrito")


@login_required
def confirmar_pedido(request):
    items, total = detallar(request)
    if not items:
        messages.error(request, "Tu carrito está vacío.")
        return redirect("lista_productos")
    if request.method == "POST":
        direccion = request.POST.get("direccion", "").strip()
        telefono = request.POST.get("telefono", "").strip()
        if not direccion or not telefono:
            messages.error(request, "La dirección y el teléfono son obligatorios.")
        else:
            try:
                with transaction.atomic():
                    pedido = Pedido.objects.create(
                        usuario=request.user,
                        direccion=direccion,
                        telefono=telefono,
                    )
                    for item in items:
                        producto = Producto.objects.select_for_update().get(id=item["producto"].id)
                        if item["cantidad"] > producto.stock:
                            raise ValueError("El stock cambió mientras confirmabas la compra.")
                        producto.stock -= item["cantidad"]
                        producto.save()
                        DetallePedido.objects.create(
                            pedido=pedido,
                            producto=producto,
                            cantidad=item["cantidad"],
                            precio_unitario=producto.precio,
                        )
            except ValueError as error:
                messages.error(request, str(error))
            else:
                vaciar(request)
                messages.success(request, f"Pedido #{pedido.id} confirmado.")
                return redirect("detalle_pedido", id=pedido.id)
    perfil = getattr(request.user, "perfil", None)
    direccion = perfil.direccion if perfil else ""
    telefono = perfil.telefono if perfil else ""
    return render(request, "pedidos/confirmar.html", {
        "items": items,
        "total": total,
        "direccion": direccion,
        "telefono": telefono,
    })


@login_required
def mis_pedidos(request):
    return render(request, "pedidos/mis_pedidos.html", {
        "pedidos": Pedido.objects.filter(usuario=request.user)
    })


@login_required
def detalle_pedido(request, id):
    pedido = get_object_or_404(Pedido, id=id, usuario=request.user)
    return render(request, "pedidos/detalle.html", {"pedido": pedido})
