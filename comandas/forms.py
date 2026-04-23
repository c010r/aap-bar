from django import forms

from mesas.models import Mesa
from productos.models import Producto

from .models import Comanda, DetalleComanda


class FormularioAperturaComanda(forms.ModelForm):
    class Meta:
        model = Comanda
        fields = ["mesa", "observaciones"]
        widgets = {
            "mesa": forms.Select(attrs={"class": "form-select"}),
            "observaciones": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        mesas_ocupadas = Comanda.objects.filter(
            estado=Comanda.Estado.ABIERTA
        ).values_list("mesa_id", flat=True)
        self.fields["mesa"].queryset = (
            Mesa.objects.filter(activa=True)
            .exclude(estado=Mesa.Estado.INACTIVA)
            .exclude(pk__in=mesas_ocupadas)
            .order_by("sector", "nombre")
        )


class FormularioDetalleComanda(forms.Form):
    producto = forms.ModelChoiceField(
        label="Producto",
        queryset=Producto.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    cantidad = forms.IntegerField(
        label="Cantidad",
        min_value=1,
        initial=1,
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": "1", "step": "1"}
        ),
    )
    observaciones = forms.CharField(
        label="Observaciones",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["producto"].queryset = Producto.objects.filter(
            activo=True,
            disponible=True,
            categoria__activo=True,
        ).select_related("categoria")


class FormularioEditarDetalleComanda(forms.ModelForm):
    class Meta:
        model = DetalleComanda
        fields = ["cantidad", "observaciones"]
        widgets = {
            "cantidad": forms.NumberInput(
                attrs={"class": "form-control form-control-sm", "min": "1", "step": "1"}
            ),
            "observaciones": forms.TextInput(
                attrs={"class": "form-control form-control-sm"}
            ),
        }
