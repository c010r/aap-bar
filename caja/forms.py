from django import forms
from django.utils import timezone

from .models import Caja, MovimientoCaja


class FormularioAperturaCaja(forms.Form):
    fecha = forms.DateField(
        label="Fecha",
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    monto_inicial = forms.DecimalField(
        label="Monto inicial",
        min_value=0,
        decimal_places=2,
        max_digits=12,
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": "0", "step": "0.01"}
        ),
    )
    observaciones = forms.CharField(
        label="Observaciones",
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}),
    )


class FormularioMovimientoCaja(forms.Form):
    tipo = forms.ChoiceField(
        label="Tipo",
        choices=MovimientoCaja.Tipo.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    concepto = forms.CharField(
        label="Concepto",
        max_length=180,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    monto = forms.DecimalField(
        label="Monto",
        min_value=0.01,
        decimal_places=2,
        max_digits=12,
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": "0.01", "step": "0.01"}
        ),
    )
    medio_pago = forms.ChoiceField(
        label="Medio de pago",
        choices=MovimientoCaja.MedioPago.choices,
        initial=MovimientoCaja.MedioPago.EFECTIVO,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    observaciones = forms.CharField(
        label="Observaciones",
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}),
    )


class FormularioCierreCaja(forms.Form):
    monto_final = forms.DecimalField(
        label="Monto final contado",
        min_value=0,
        decimal_places=2,
        max_digits=12,
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": "0", "step": "0.01"}
        ),
    )
    observaciones = forms.CharField(
        label="Observaciones de cierre",
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3}),
    )
