from django import forms

from .models import Pedido


class ConfirmarPedidoForm(forms.Form):
    direccion_entrega = forms.CharField(
        label="Dirección de entrega",
        max_length=200,
    )
    metodo_pago = forms.ChoiceField(
        label="Método de pago",
        choices=Pedido.METODOS_PAGO,
    )
    notas = forms.CharField(
        label="Notas para la entrega",
        max_length=200,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
