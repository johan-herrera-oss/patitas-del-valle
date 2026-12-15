from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from app_catalogo.models import Producto

from .carrito import agregar, detallar, fijar, quitar, vaciar
from .forms import ConfirmarPedidoForm
from .models import DetallePedido, Pedido

PEDIDO_MINIMO = 20000


def ver_carrito(request):
    productos, total = detallar(request)
    return render(request, "pedidos/carrito.html", {"items": productos, "total": total})


@require_POST
def agregar_al_carrito(request, id):
    producto = get_object_or_404(Producto, id=id, disponible=True)
    try:
        cantidad = int(request.POST.get("cantidad", ""))
    except (TypeError, ValueError):
        messages.error(request, "Escribe una cantidad válida.")
        return redirect("ver_carrito")
    if cantidad < 1:
        messages.error(request, "La cantidad debe ser de al menos una unidad.")
        return redirect("ver_carrito")
    try:
        actual = int(request.session.get("carrito", {}).get(str(id), 0))
    except (TypeError, ValueError):
        messages.error(request, "No se pudo validar la cantidad que ya está en el carrito.")
        return redirect("ver_carrito")
    if actual < 0:
        messages.error(request, "El carrito contiene una cantidad no válida.")
        return redirect("ver_carrito")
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
        cantidad = int(request.POST.get("cantidad", ""))
    except (TypeError, ValueError):
        messages.error(request, "Escribe una cantidad válida.")
        return redirect("ver_carrito")
    if cantidad < 0:
        messages.error(request, "La cantidad no puede ser negativa.")
    elif cantidad == 0:
        fijar(request, id, cantidad)
        messages.info(request, "Producto quitado del carrito.")
    elif cantidad > producto.stock:
        messages.error(request, "La cantidad supera el stock disponible.")
    else:
        fijar(request, id, cantidad)
        messages.info(request, "Carrito actualizado.")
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
        messages.warning(request, "Tu carrito está vacío.")
        return redirect("lista_productos")
    perfil = getattr(request.user, "perfil", None)
    form = ConfirmarPedidoForm(
        request.POST if request.method == "POST" else None,
        initial={
            "direccion_entrega": perfil.direccion if perfil else "",
            "metodo_pago": "CONTRAENTREGA",
        },
    )
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                productos_bloqueados = []
                total_actual = 0
                for item in items:
                    cantidad = item["cantidad"]
                    producto = Producto.objects.select_for_update().filter(
                        id=item["producto"].id,
                        disponible=True,
                    ).first()
                    if producto is None:
                        raise ValueError("Un producto del carrito ya no está disponible.")
                    if cantidad < 1:
                        raise ValueError("El carrito contiene una cantidad no válida.")
                    if cantidad > producto.stock:
                        raise ValueError(
                            f"Solo quedan {producto.stock} unidad(es) de «{producto.nombre}»."
                        )
                    productos_bloqueados.append((producto, cantidad))
                    total_actual += producto.precio * cantidad

                if total_actual < PEDIDO_MINIMO:
                    raise ValueError(
                        f"El valor mínimo para confirmar un pedido es ${PEDIDO_MINIMO:,}."
                    )

                pedido = Pedido.objects.create(
                    cliente=request.user,
                    direccion_entrega=form.cleaned_data["direccion_entrega"],
                    telefono=perfil.telefono if perfil else "",
                    metodo_pago=form.cleaned_data["metodo_pago"],
                    notas=form.cleaned_data["notas"],
                    total=total_actual,
                )
                for producto, cantidad in productos_bloqueados:
                    producto.stock -= cantidad
                    producto.save(update_fields=["stock"])
                    DetallePedido.objects.create(
                        pedido=pedido,
                        producto=producto,
                        nombre_producto=producto.nombre,
                        cantidad=cantidad,
                        precio_unitario=producto.precio,
                    )
        except ValueError as error:
            form.add_error(None, str(error))
        else:
            vaciar(request)
            messages.success(request, f"Pedido #{pedido.id} confirmado.")
            return redirect("detalle_pedido", id=pedido.id)
    return render(request, "pedidos/confirmar.html", {
        "items": items,
        "total": total,
        "form": form,
    })


@login_required
def mis_pedidos(request):
    return render(request, "pedidos/mis_pedidos.html", {
        "pedidos": Pedido.objects.filter(cliente=request.user)
    })


@login_required
def detalle_pedido(request, id):
    pedido = get_object_or_404(Pedido, id=id, cliente=request.user)
    return render(request, "pedidos/detalle.html", {"pedido": pedido})
