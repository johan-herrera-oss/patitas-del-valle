from decimal import Decimal


def leer(request):
    return request.session.get("carrito", {})


def guardar(request, carrito):
    request.session["carrito"] = carrito
    request.session.modified = True


def agregar(request, producto_id, cantidad=1):
    carrito = leer(request)
    clave = str(producto_id)
    carrito[clave] = int(carrito.get(clave, 0)) + int(cantidad)
    guardar(request, carrito)


def fijar(request, producto_id, cantidad):
    carrito = leer(request)
    clave = str(producto_id)
    if cantidad > 0:
        carrito[clave] = int(cantidad)
    else:
        carrito.pop(clave, None)
    guardar(request, carrito)


def quitar(request, producto_id):
    carrito = leer(request)
    carrito.pop(str(producto_id), None)
    guardar(request, carrito)


def vaciar(request):
    guardar(request, {})


def cantidad_total(request):
    return sum(int(cantidad) for cantidad in leer(request).values())


def detallar(request):
    from app_catalogo.models import Producto

    productos = []
    total = Decimal("0")
    for producto_id, cantidad in leer(request).items():
        try:
            producto = Producto.objects.get(id=int(producto_id), disponible=True)
        except Producto.DoesNotExist:
            continue
        cantidad = int(cantidad)
        subtotal = producto.precio * cantidad
        total += subtotal
        productos.append({"producto": producto, "cantidad": cantidad, "subtotal": subtotal})
    return productos, total
