from .carrito import cantidad_total


def datos_carrito(request):
    return {"cantidad_carrito": cantidad_total(request)}
