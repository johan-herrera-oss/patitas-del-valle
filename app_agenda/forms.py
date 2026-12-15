from django import forms

from app_usuarios.models import Mascota


class CitaForm(forms.Form):
    mascota = forms.ModelChoiceField(
        label="Mascota",
        queryset=Mascota.objects.none(),
        empty_label="Selecciona una mascota",
    )
    fecha_hora = forms.DateTimeField(
        label="Fecha y hora",
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local", "step": "1800"},
            format="%Y-%m-%dT%H:%M",
        ),
    )
    observaciones = forms.CharField(
        label="Notas para el equipo",
        max_length=200,
        required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    def __init__(self, *args, mascotas, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["mascota"].queryset = mascotas
