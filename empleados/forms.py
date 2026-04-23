from django import forms
from django.utils import timezone

from usuarios.models import Usuario

from .models import Empleado


class FormularioEmpleado(forms.ModelForm):
    class Meta:
        model = Empleado
        fields = [
            "cedula",
            "nombres",
            "apellidos",
            "telefono",
            "email",
            "direccion",
            "fecha_ingreso",
            "cargo",
            "salario",
            "activo",
            "puede_acceder_al_sistema",
            "usuario",
        ]
        widgets = {
            "cedula": forms.TextInput(attrs={"class": "form-control"}),
            "nombres": forms.TextInput(attrs={"class": "form-control"}),
            "apellidos": forms.TextInput(attrs={"class": "form-control"}),
            "telefono": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "direccion": forms.TextInput(attrs={"class": "form-control"}),
            "fecha_ingreso": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "cargo": forms.Select(attrs={"class": "form-select"}),
            "salario": forms.NumberInput(
                attrs={"class": "form-control", "min": "0", "step": "0.01"}
            ),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "puede_acceder_al_sistema": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "usuario": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        empleado_id = self.instance.pk if self.instance else None
        usuarios_ocupados = (
            Empleado.objects.exclude(pk=empleado_id)
            .exclude(usuario__isnull=True)
            .values_list("usuario_id", flat=True)
        )
        self.fields["usuario"].queryset = Usuario.objects.exclude(
            pk__in=usuarios_ocupados
        ).order_by("nombres", "apellidos", "email")
        self.fields["usuario"].empty_label = "Sin usuario relacionado"

    def clean_cedula(self):
        cedula = self.cleaned_data["cedula"].strip()
        consulta = Empleado.objects.filter(cedula__iexact=cedula)
        if self.instance.pk:
            consulta = consulta.exclude(pk=self.instance.pk)
        if consulta.exists():
            raise forms.ValidationError("Ya existe un empleado con esa cédula.")
        return cedula

    def clean_fecha_ingreso(self):
        fecha_ingreso = self.cleaned_data["fecha_ingreso"]
        if fecha_ingreso > timezone.localdate():
            raise forms.ValidationError(
                "La fecha de ingreso no puede ser posterior a hoy."
            )
        return fecha_ingreso

    def clean(self):
        datos = super().clean()
        puede_acceder = datos.get("puede_acceder_al_sistema")
        usuario = datos.get("usuario")
        activo = datos.get("activo")

        if puede_acceder and usuario is None:
            raise forms.ValidationError(
                "Seleccioná un usuario relacionado para permitir acceso al sistema."
            )
        if usuario is not None and not activo:
            raise forms.ValidationError(
                "Un empleado inactivo no puede quedar asociado a un usuario."
            )

        return datos
