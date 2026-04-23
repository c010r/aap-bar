from django import forms

from .models import CategoriaProducto, Producto


class FormularioCategoriaProducto(forms.ModelForm):
    class Meta:
        model = CategoriaProducto
        fields = ["nombre", "descripcion", "activo"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "descripcion": forms.Textarea(
                attrs={"class": "form-control", "rows": 4}
            ),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data["nombre"].strip()
        consulta = CategoriaProducto.objects.filter(nombre__iexact=nombre)
        if self.instance.pk:
            consulta = consulta.exclude(pk=self.instance.pk)
        if consulta.exists():
            raise forms.ValidationError("Ya existe una categoría con ese nombre.")
        return nombre


class FormularioProducto(forms.ModelForm):
    class Meta:
        model = Producto
        fields = [
            "categoria",
            "nombre",
            "descripcion",
            "precio",
            "costo",
            "disponible",
            "imagen",
            "tiempo_estimado_preparacion",
            "stock_controlado",
            "activo",
        ]
        widgets = {
            "categoria": forms.Select(attrs={"class": "form-select"}),
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "descripcion": forms.Textarea(
                attrs={"class": "form-control", "rows": 4}
            ),
            "precio": forms.NumberInput(
                attrs={"class": "form-control", "min": "0", "step": "0.01"}
            ),
            "costo": forms.NumberInput(
                attrs={"class": "form-control", "min": "0", "step": "0.01"}
            ),
            "disponible": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "imagen": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "tiempo_estimado_preparacion": forms.NumberInput(
                attrs={"class": "form-control", "min": "0", "step": "1"}
            ),
            "stock_controlado": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["categoria"].queryset = CategoriaProducto.objects.filter(
            activo=True
        ).order_by("nombre")

        if self.instance.pk and self.instance.categoria_id:
            self.fields["categoria"].queryset = (
                CategoriaProducto.objects.filter(activo=True)
                | CategoriaProducto.objects.filter(pk=self.instance.categoria_id)
            ).distinct()

    def clean_nombre(self):
        return self.cleaned_data["nombre"].strip()

    def clean(self):
        datos = super().clean()
        categoria = datos.get("categoria")
        nombre = datos.get("nombre")
        activo = datos.get("activo")
        disponible = datos.get("disponible")

        if categoria and activo and not categoria.activo:
            raise forms.ValidationError(
                "No se puede activar un producto de una categoría inactiva."
            )

        if activo is False and disponible:
            raise forms.ValidationError(
                "Un producto inactivo no puede quedar marcado como disponible."
            )

        if categoria and nombre:
            consulta = Producto.objects.filter(
                categoria=categoria,
                nombre__iexact=nombre,
            )
            if self.instance.pk:
                consulta = consulta.exclude(pk=self.instance.pk)
            if consulta.exists():
                raise forms.ValidationError(
                    "Ya existe un producto con ese nombre en la categoría seleccionada."
                )

        return datos
