from django import forms
from django.utils import timezone

from mesas.models import Mesa

from .models import Reserva


class FormularioReserva(forms.ModelForm):
    class Meta:
        model = Reserva
        fields = [
            "nombre_cliente",
            "telefono",
            "fecha",
            "hora",
            "cantidad_personas",
            "mesa",
            "observaciones",
            "estado",
        ]
        widgets = {
            "nombre_cliente": forms.TextInput(attrs={"class": "form-control"}),
            "telefono": forms.TextInput(attrs={"class": "form-control"}),
            "fecha": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "hora": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
            "cantidad_personas": forms.NumberInput(
                attrs={"class": "form-control", "min": "1", "step": "1"}
            ),
            "mesa": forms.Select(attrs={"class": "form-select"}),
            "observaciones": forms.Textarea(
                attrs={"class": "form-control", "rows": 4}
            ),
            "estado": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["mesa"].queryset = Mesa.objects.filter(activa=True).order_by(
            "sector",
            "nombre",
        )
        if self.instance.pk and self.instance.mesa_id:
            self.fields["mesa"].queryset = (
                Mesa.objects.filter(activa=True)
                | Mesa.objects.filter(pk=self.instance.mesa_id)
            ).distinct()
        self.fields["mesa"].empty_label = "Sin mesa asignada"

    def clean(self):
        datos = super().clean()
        fecha = datos.get("fecha")
        hora = datos.get("hora")
        mesa = datos.get("mesa")
        estado = datos.get("estado")
        cantidad_personas = datos.get("cantidad_personas")

        fecha_original = self.instance.fecha if self.instance.pk else None
        fecha_cambiada = fecha_original is None or fecha != fecha_original
        if fecha and fecha_cambiada and fecha < timezone.localdate():
            raise forms.ValidationError("La fecha de la reserva no puede ser pasada.")

        if mesa:
            if not mesa.activa or mesa.estado == Mesa.Estado.INACTIVA:
                raise forms.ValidationError("No se puede reservar una mesa inactiva.")
            if cantidad_personas and cantidad_personas > mesa.capacidad:
                raise forms.ValidationError(
                    "La cantidad de personas supera la capacidad de la mesa."
                )

        if mesa and fecha and hora and estado in [
            Reserva.Estado.PENDIENTE,
            Reserva.Estado.CONFIRMADA,
        ]:
            consulta = Reserva.objects.filter(
                mesa=mesa,
                fecha=fecha,
                hora=hora,
                estado__in=[Reserva.Estado.PENDIENTE, Reserva.Estado.CONFIRMADA],
            )
            if self.instance.pk:
                consulta = consulta.exclude(pk=self.instance.pk)
            if consulta.exists():
                raise forms.ValidationError(
                    "Ya existe una reserva activa para esa mesa, fecha y hora."
                )

        return datos
