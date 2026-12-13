"""Formulario de registro diario de actividades del SGR (EVA 3)."""

from django import forms
from django.db.models import Q
from django.utils import timezone

from seguridadAPP.models import PerfilUsuario
from seguridadAPP.perfiles import ADMINISTRADOR, ADMINISTRATIVO, SUPERVISOR, perfil_de
from sgr_maestrosAPP.models import CatalogoActividad

from .models import RegistroActividad


def funcionarios_asignables(usuario):
    """
    Funcionarios a cuyo nombre el usuario puede registrar una actividad.

    - Administrador: los Administrativos activos de cualquier delegación.
    - Supervisor: solo los Administrativos activos de SU delegación.
    - Administrativo: ninguno (siempre registra a su propio nombre).

    El queryset es el que valida el servidor: un id fuera de este ámbito
    enviado a mano en el POST se rechaza como opción inválida.
    """
    perfil = perfil_de(usuario)
    if perfil not in (ADMINISTRADOR, SUPERVISOR):
        return PerfilUsuario.objects.none()

    funcionarios = PerfilUsuario.objects.filter(
        usuario__is_active=True,
        usuario__groups__name=ADMINISTRATIVO,
        delegacion__isnull=False,
    ).exclude(usuario=usuario)

    if perfil == SUPERVISOR:
        try:
            delegacion_id = usuario.perfil.delegacion_id
        except PerfilUsuario.DoesNotExist:
            delegacion_id = None
        if delegacion_id is None:
            return PerfilUsuario.objects.none()
        funcionarios = funcionarios.filter(delegacion_id=delegacion_id)

    return funcionarios.select_related("usuario", "delegacion").distinct().order_by(
        "delegacion__nombre", "usuario__first_name", "usuario__last_name"
    )


class RegistroActividadForm(forms.ModelForm):
    """Recibe datos del vecino; los campos de control los define el servidor."""

    class Meta:
        model = RegistroActividad
        fields = [
            "actividad",
            "fecha_actividad",
            "solicitante_tipo",
            "nombre_usuario",
            "telefono_usuario",
            "rut_usuario",
            "detalle",
            "evidencia",
            "ingresa_tubo",
            "es_emergencia",
            "estado_tubo",
        ]
        labels = {
            "actividad": "Actividad realizada",
            "fecha_actividad": "Fecha de la actividad",
            "solicitante_tipo": "Tipo de solicitante",
            "nombre_usuario": "Nombre del vecino o usuario",
            "telefono_usuario": "Teléfono del vecino o usuario",
            "detalle": "Detalle de la gestión",
            "rut_usuario": "RUT del vecino o usuario (opcional)",
            "evidencia": "Evidencia (opcional)",
            "ingresa_tubo": "Ingresar al tubo de seguimiento",
            "es_emergencia": "Es una emergencia",
            "estado_tubo": "Estado en el tubo",
        }
        help_texts = {
            "nombre_usuario": "Si falta el nombre, el registro se guarda sin puntaje.",
            "telefono_usuario": (
                "Teléfono chileno de 9 dígitos (también acepta +56). "
                "Si falta o no es válido, el registro se guarda sin puntaje."
            ),
            "detalle": "Máximo 1.000 caracteres.",
            "rut_usuario": "Permite buscar el caso en el tubo por RUT. Se valida con Módulo 11.",
            "evidencia": "Foto, acta o documento que respalda la gestión (PDF, JPG o PNG, máx. 10 MB).",
            "ingresa_tubo": (
                "Marque si la solicitud requiere seguimiento hasta su solución "
                "(no todas las actividades ingresan al tubo)."
            ),
        }
        widgets = {
            "actividad": forms.Select(attrs={"class": "form-select"}),
            "fecha_actividad": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"class": "form-control", "type": "date"},
            ),
            "solicitante_tipo": forms.Select(attrs={"class": "form-select"}),
            "nombre_usuario": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Nombre y apellido",
                "autocomplete": "name",
            }),
            "telefono_usuario": forms.TextInput(attrs={
                "class": "form-control",
                "type": "tel",
                "placeholder": "912345678",
                "autocomplete": "tel",
            }),
            "rut_usuario": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "12.345.678-5",
            }),
            "evidencia": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": ".pdf,.jpg,.jpeg,.png",
            }),
            "ingresa_tubo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "es_emergencia": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "estado_tubo": forms.Select(attrs={"class": "form-select"}),
            "detalle": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "maxlength": 1000,
                "placeholder": "Describe brevemente la actividad realizada",
            }),
        }

    def __init__(self, *args, funcionario=None, usuario=None, **kwargs):
        """La vista debe pasar el PerfilUsuario autenticado, no datos del POST."""
        self.funcionario = funcionario
        self.usuario = usuario
        super().__init__(*args, **kwargs)

        # Supervisor y Administrador pueden registrar una actividad a nombre
        # de un funcionario de su ámbito (solo al crear, nunca al editar).
        if usuario is not None and not self.instance.pk:
            asignables = funcionarios_asignables(usuario)
            if perfil_de(usuario) in (ADMINISTRADOR, SUPERVISOR):
                sin_ficha = funcionario is None
                self.fields["para_funcionario"] = forms.ModelChoiceField(
                    queryset=asignables,
                    required=sin_ficha,
                    empty_label=(
                        "Seleccione el funcionario" if sin_ficha
                        else "A mi nombre (yo realicé la gestión)"
                    ),
                    label="Registrar a nombre de",
                    help_text=(
                        "Elija al funcionario de la delegación que realizó la gestión: "
                        "le aparecerá en «Mis actividades» y quedará registrado que usted "
                        "la cargó. Usted no podrá verificarla; la verifica otro Coordinador "
                        "o el Administrador."
                    ),
                    widget=forms.Select(attrs={"class": "form-select"}),
                )
                self.fields["para_funcionario"].label_from_instance = (
                    lambda p: f"{p.usuario.get_full_name() or p.usuario.username}"
                    f" ({p.delegacion.nombre})"
                )
                self.order_fields(["para_funcionario"])

        # Solo se pueden seleccionar actividades activas del catálogo.
        # Si se edita un registro histórico, se conserva su actividad.
        filtro = Q(activo=True)
        if self.instance.pk and self.instance.actividad_id:
            filtro |= Q(pk=self.instance.actividad_id)
        self.fields["actividad"].queryset = CatalogoActividad.objects.filter(
            filtro
        ).distinct().order_by("nombre")

        if not self.is_bound and not self.instance.pk:
            self.initial.setdefault("fecha_actividad", timezone.localdate())

        # El estado del tubo solo importa si el registro ingresa al tubo.
        self.fields["estado_tubo"].required = False

    def clean_nombre_usuario(self):
        return " ".join((self.cleaned_data.get("nombre_usuario") or "").split())

    def clean_estado_tubo(self):
        return self.cleaned_data.get("estado_tubo") or RegistroActividad.TUBO_EN_PROCESO

    def clean_rut_usuario(self):
        from seguridadAPP.models import normalizar_rut

        rut = (self.cleaned_data.get("rut_usuario") or "").strip()
        return normalizar_rut(rut) if rut else ""

    def clean_telefono_usuario(self):
        # No rechazar contactos incompletos: R2 exige guardar sin puntaje.
        return (self.cleaned_data.get("telefono_usuario") or "").strip()

    def clean(self):
        datos = super().clean()
        elegido = datos.get("para_funcionario")
        if elegido is not None:
            self.funcionario = elegido
        elif "para_funcionario" in self.fields and self.funcionario is None:
            self.add_error("para_funcionario", "Seleccione el funcionario que realizó la gestión.")
        return datos

    def save(self, commit=True):
        if self.funcionario is None or self.funcionario.pk is None:
            raise ValueError(
                "La vista debe indicar el PerfilUsuario del funcionario autenticado."
            )

        registro = super().save(commit=False)
        registro.funcionario = self.funcionario
        if registro.pk is None and self.usuario is not None:
            registro.registrado_por = self.usuario

        evidencia = self.cleaned_data.get("evidencia")
        if evidencia and "evidencia" in self.changed_data:
            registro.evidencia_nombre = evidencia.name[:255]
        elif not evidencia:
            registro.evidencia_nombre = ""

        # Corregido por el funcionario: vuelve a la revisión del delegado.
        if registro.estado_verificacion in (
            RegistroActividad.RECHAZADA,
            RegistroActividad.ANTECEDENTES,
        ):
            registro.estado_verificacion = RegistroActividad.PENDIENTE
        if commit:
            # El modelo aplica R1-R5, el cierre semanal y el límite de 7.
            registro.save()
        return registro
