from django import forms

from .models import Mesa


class FormularioMesa(forms.ModelForm):
    class Meta:
        model = Mesa
        fields = ["nombre", "capacidad", "sector", "estado", "activa"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "capacidad": forms.NumberInput(
                attrs={"class": "form-control", "min": "1", "step": "1"}
            ),
            "sector": forms.TextInput(attrs={"class": "form-control"}),
            "estado": forms.Select(attrs={"class": "form-select"}),
            "activa": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        consulta = Mesa.objects.filter(nombre__iexact=nombre)
        if self.instance.pk:
            consulta = consulta.exclude(pk=self.instance.pk)
        if consulta.exists():
            raise forms.ValidationError("Ya existe una mesa con ese número o nombre.")
        return nombre

    def clean(self):
        datos = super().clean()
        activa = datos.get("activa")
        estado = datos.get("estado")

        if not activa and estado != Mesa.Estado.INACTIVA:
            datos["estado"] = Mesa.Estado.INACTIVA
        if activa and estado == Mesa.Estado.INACTIVA:
            raise forms.ValidationError(
                "Una mesa activa no puede quedar con estado inactiva."
            )

        return datos


class FormularioCambioEstadoMesa(forms.Form):
    estado = forms.ChoiceField(
        label="Estado",
        choices=Mesa.Estado.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, mesa, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.mesa = mesa

    def clean_estado(self):
        estado = self.cleaned_data["estado"]
        if not self.mesa.activa and estado != Mesa.Estado.INACTIVA:
            raise forms.ValidationError("No se puede operar una mesa inactiva.")
        return estado
