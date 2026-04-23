from django import forms

from .models import ConfiguracionNegocio


class FormularioConfiguracionNegocio(forms.ModelForm):
    class Meta:
        model = ConfiguracionNegocio
        fields = [
            "nombre",
            "subtitulo_menu",
            "descripcion_menu",
            "telefono",
            "whatsapp",
            "email",
            "direccion",
            "horario_atencion",
            "instagram",
            "url_menu_publico",
            "color_principal",
            "mostrar_precios",
            "menu_publico_activo",
        ]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control"}),
            "subtitulo_menu": forms.TextInput(attrs={"class": "form-control"}),
            "descripcion_menu": forms.Textarea(
                attrs={"class": "form-control", "rows": 4}
            ),
            "telefono": forms.TextInput(attrs={"class": "form-control"}),
            "whatsapp": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "direccion": forms.TextInput(attrs={"class": "form-control"}),
            "horario_atencion": forms.TextInput(attrs={"class": "form-control"}),
            "instagram": forms.URLInput(attrs={"class": "form-control"}),
            "url_menu_publico": forms.URLInput(attrs={"class": "form-control"}),
            "color_principal": forms.TextInput(
                attrs={"class": "form-control", "type": "color"}
            ),
            "mostrar_precios": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
            "menu_publico_activo": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }
