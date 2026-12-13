from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory
from django.utils import timezone

from quedadas.models import Quedada

from .models import Encuesta, OpcionEncuesta

DATETIME_LOCAL_INPUT_FORMATS = [
    "%Y-%m-%dT%H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
]


class EncuestaForm(forms.ModelForm):
    """Formulario principal de creación y edición de encuestas."""

    fecha_inicio = forms.DateTimeField(
        label="Fecha de inicio",
        required=False,
        input_formats=DATETIME_LOCAL_INPUT_FORMATS,
        widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M",
            attrs={"type": "datetime-local", "class": "input"},
        ),
        help_text="Opcional. Si se deja vacío estará disponible de inmediato.",
    )
    fecha_fin = forms.DateTimeField(
        label="Fecha límite de votación",
        required=False,
        input_formats=DATETIME_LOCAL_INPUT_FORMATS,
        widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M",
            attrs={"type": "datetime-local", "class": "input"},
        ),
        help_text="Opcional. Al llegar esta fecha dejará de admitir votos.",
    )

    class Meta:
        model = Encuesta
        fields = (
            "titulo",
            "categoria",
            "descripcion",
            "quedada",
            "tipo_seleccion",
            "archivo_pdf",
            "nombre_pdf",
            "fecha_inicio",
            "fecha_fin",
            "activa",
            "mostrar_resultados",
            "permitir_comentario",
            "etiqueta_comentario",
        )
        widgets = {
            "titulo": forms.TextInput(
                attrs={
                    "class": "input",
                    "placeholder": "Ej.: Elección de menú para la cena de verano",
                    "required": True,
                }
            ),
            "categoria": forms.Select(attrs={"class": "input"}),
            "descripcion": forms.Textarea(
                attrs={
                    "class": "input min-h-24 resize-y",
                    "rows": 3,
                    "placeholder": "Describe los detalles del evento, menú, viaje o instrucciones para votar...",
                }
            ),
            "quedada": forms.Select(attrs={"class": "input"}),
            "tipo_seleccion": forms.Select(attrs={"class": "input"}),
            "archivo_pdf": forms.ClearableFileInput(
                attrs={
                    "accept": "application/pdf,.pdf",
                    "class": (
                        "block w-full text-sm text-stone-700 "
                        "file:mr-4 file:rounded-lg file:border-0 file:bg-brand-50 "
                        "file:px-4 file:py-2.5 file:text-sm file:font-semibold "
                        "file:text-brand-700 hover:file:bg-brand-100"
                    ),
                }
            ),
            "nombre_pdf": forms.TextInput(
                attrs={
                    "class": "input",
                    "placeholder": "Ej.: Ver menú completo del restaurante (PDF)",
                }
            ),
            "activa": forms.CheckboxInput(
                attrs={"class": "size-5 rounded border-stone-300 accent-brand-600"}
            ),
            "mostrar_resultados": forms.CheckboxInput(
                attrs={"class": "size-5 rounded border-stone-300 accent-brand-600"}
            ),
            "permitir_comentario": forms.CheckboxInput(
                attrs={"class": "size-5 rounded border-stone-300 accent-brand-600"}
            ),
            "etiqueta_comentario": forms.TextInput(
                attrs={
                    "class": "input",
                    "placeholder": "Observaciones, alergias o comentarios (opcional)",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["quedada"].queryset = Quedada.objects.order_by("-fecha", "-hora")
        self.fields["quedada"].empty_label = "Sin quedada asociada (solo sección general)"

        if self.instance and self.instance.pk:
            for campo in ("fecha_inicio", "fecha_fin"):
                valor = getattr(self.instance, campo, None)
                if valor:
                    self.initial[campo] = timezone.localtime(valor).strftime(
                        "%Y-%m-%dT%H:%M"
                    )

    def clean(self):
        cleaned = super().clean()
        inicio = cleaned.get("fecha_inicio")
        fin = cleaned.get("fecha_fin")
        if inicio and fin and fin <= inicio:
            self.add_error(
                "fecha_fin",
                "La fecha límite debe ser posterior a la fecha de inicio.",
            )
        return cleaned


class OpcionEncuestaForm(forms.ModelForm):
    """Formulario individual para cada opción de una encuesta."""

    class Meta:
        model = OpcionEncuesta
        fields = ("texto", "descripcion", "orden")
        widgets = {
            "texto": forms.TextInput(
                attrs={
                    "class": "input",
                    "placeholder": "Ej.: Menú 1 — Paella valenciana",
                }
            ),
            "descripcion": forms.TextInput(
                attrs={
                    "class": "input",
                    "placeholder": "Detalle opcional (ej.: Entrantes + plato + postre · 24€)",
                }
            ),
            "orden": forms.NumberInput(
                attrs={
                    "class": "input text-center",
                    "min": 0,
                    "max": 999,
                }
            ),
        }


class BaseOpcionFormSet(BaseInlineFormSet):
    """Valida que toda encuesta tenga al menos dos opciones activas."""

    def clean(self):
        super().clean()
        if any(self.errors):
            return

        validas = 0
        for form in self.forms:
            if not getattr(form, "cleaned_data", None):
                continue
            if self.can_delete and self._should_delete_form(form):
                continue
            texto = (form.cleaned_data.get("texto") or "").strip()
            if texto:
                validas += 1

        if validas < 2:
            raise forms.ValidationError(
                "Debes incluir al menos 2 opciones válidas para la encuesta."
            )


OpcionEncuestaFormSet = inlineformset_factory(
    Encuesta,
    OpcionEncuesta,
    form=OpcionEncuestaForm,
    formset=BaseOpcionFormSet,
    extra=3,
    can_delete=True,
)

OpcionEncuestaEditFormSet = inlineformset_factory(
    Encuesta,
    OpcionEncuesta,
    form=OpcionEncuestaForm,
    formset=BaseOpcionFormSet,
    extra=1,
    can_delete=True,
)
