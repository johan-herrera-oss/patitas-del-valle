from django.contrib import admin

from .models import Categoria, Producto, Servicio


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre",)
    search_fields = ("nombre",)


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "categoria", "precio", "stock", "disponible", "alerta_stock")
    list_editable = ("precio", "stock", "disponible")
    list_filter = ("categoria", "disponible")
    search_fields = ("nombre", "categoria__nombre")

    @admin.display(description="Estado de inventario")
    def alerta_stock(self, obj):
        if obj.stock == 0:
            return "SIN STOCK"
        if obj.stock < 5:
            return "STOCK BAJO"
        return "DISPONIBLE"


@admin.register(Servicio)
class ServicioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tipo", "precio", "duracion_minutos", "activo")
    list_filter = ("tipo", "activo")
    search_fields = ("nombre",)
    list_editable = ("precio", "activo")
