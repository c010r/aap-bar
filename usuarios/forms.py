from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password

from .models import Usuario


class FormularioLogin(forms.Form):
    email = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "usuario@restopub.com",
                "autocomplete": "email",
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Ingresá tu contraseña",
                "autocomplete": "current-password",
            }
        ),
    )

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.request = request
        self.usuario = None

    def clean(self):
        datos = super().clean()
        email = datos.get("email")
        password = datos.get("password")

        if email and password:
            self.usuario = authenticate(
                self.request,
                username=email,
                password=password,
            )
            if self.usuario is None:
                raise forms.ValidationError("Email o contraseña incorrectos.")
            if not self.usuario.is_active:
                raise forms.ValidationError("El usuario se encuentra inactivo.")

        return datos

    def get_user(self):
        return self.usuario


class FormularioUsuario(forms.ModelForm):
    password = forms.CharField(
        label="Contraseña",
        required=False,
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "new-password"}
        ),
    )
    confirmar_password = forms.CharField(
        label="Confirmar contraseña",
        required=False,
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "new-password"}
        ),
    )

    class Meta:
        model = Usuario
        fields = [
            "email",
            "nombres",
            "apellidos",
            "telefono",
            "rol",
            "activo",
            "debe_cambiar_password",
        ]
        widgets = {
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "nombres": forms.TextInput(attrs={"class": "form-control"}),
            "apellidos": forms.TextInput(attrs={"class": "form-control"}),
            "telefono": forms.TextInput(attrs={"class": "form-control"}),
            "rol": forms.Select(attrs={"class": "form-select"}),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "debe_cambiar_password": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        consulta = Usuario.objects.filter(email__iexact=email)
        if self.instance.pk:
            consulta = consulta.exclude(pk=self.instance.pk)
        if consulta.exists():
            raise forms.ValidationError("Ya existe un usuario con ese email.")
        return email

    def clean(self):
        datos = super().clean()
        password = datos.get("password")
        confirmar_password = datos.get("confirmar_password")

        if not self.instance.pk and not password:
            raise forms.ValidationError("La contraseña es obligatoria al crear usuario.")
        if password or confirmar_password:
            if password != confirmar_password:
                raise forms.ValidationError("Las contraseñas no coinciden.")
            validate_password(password)

        return datos

    def save(self, commit=True):
        usuario = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            usuario.set_password(password)
        if commit:
            usuario.save()
        return usuario


class FormularioCambioPasswordUsuario(forms.Form):
    password = forms.CharField(
        label="Nueva contraseña",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "new-password"}
        ),
    )
    confirmar_password = forms.CharField(
        label="Confirmar contraseña",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "new-password"}
        ),
    )
    debe_cambiar_password = forms.BooleanField(
        label="Solicitar cambio al ingresar",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def clean(self):
        datos = super().clean()
        password = datos.get("password")
        confirmar_password = datos.get("confirmar_password")
        if password != confirmar_password:
            raise forms.ValidationError("Las contraseñas no coinciden.")
        validate_password(password)
        return datos


class FormularioPerfilUsuario(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ["nombres", "apellidos", "telefono"]
        widgets = {
            "nombres": forms.TextInput(attrs={"class": "form-control"}),
            "apellidos": forms.TextInput(attrs={"class": "form-control"}),
            "telefono": forms.TextInput(attrs={"class": "form-control"}),
        }


class FormularioCambioPasswordPropio(forms.Form):
    password_actual = forms.CharField(
        label="Contraseña actual",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "current-password"}
        ),
    )
    password_nueva = forms.CharField(
        label="Nueva contraseña",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "new-password"}
        ),
    )
    confirmar_password = forms.CharField(
        label="Confirmar nueva contraseña",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "new-password"}
        ),
    )

    def __init__(self, usuario, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario

    def clean_password_actual(self):
        password_actual = self.cleaned_data["password_actual"]
        if not self.usuario.check_password(password_actual):
            raise forms.ValidationError("La contraseña actual no es correcta.")
        return password_actual

    def clean(self):
        datos = super().clean()
        password_nueva = datos.get("password_nueva")
        confirmar_password = datos.get("confirmar_password")

        if password_nueva and confirmar_password:
            if password_nueva != confirmar_password:
                raise forms.ValidationError("Las contraseñas no coinciden.")
            validate_password(password_nueva, self.usuario)

        return datos
