import os
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from .validators import validar_correo, validar_matricula, validar_telefono
from .models import Alumno, Curso, Instructor, Inscripcion

User = get_user_model()


class BootstrapMixin:
    """Agrega las clases de Bootstrap y los placeholders a los campos."""
    placeholders = {}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre, campo in self.fields.items():
            widget = campo.widget
            if isinstance(widget, forms.CheckboxInput):
                clase = 'form-check-input'
            elif isinstance(widget, forms.Select):
                clase = 'form-select'
            else:
                clase = 'form-control'
            widget.attrs['class'] = f"{widget.attrs.get('class', '')} {clase}".strip()
            if nombre in self.placeholders:
                widget.attrs['placeholder'] = self.placeholders[nombre]
            if nombre in ('telefono', 'matricula'):
                widget.attrs['inputmode'] = 'numeric'
# ---------- Autenticación ----------

class LoginForm(BootstrapMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Correo electrónico'

    def clean_username(self):
        username = self.cleaned_data.get('username', '').strip()
        # Los correos se guardan en minúsculas al registrarse
        return username.lower() if '@' in username else username


class RegistroForm(BootstrapMixin, forms.Form):
    TIPOS = [('alumno', 'Alumno'), ('instructor', 'Instructor')]

    nombre = forms.CharField(max_length=100, label='Nombre completo')
    correo = forms.EmailField(label='Correo electrónico', validators=[validar_correo])
    telefono = forms.CharField(
        max_length=10,
        required=False,
        label='Teléfono (opcional, 10 dígitos)',
        validators=[validar_telefono],
    )
    tipo = forms.ChoiceField(choices=TIPOS, label='Tipo de usuario')
    matricula = forms.CharField(
        max_length=8,
        required=False,
        label='Matrícula (8 dígitos, solo para alumnos)',
        validators=[validar_matricula],
    )
    password1 = forms.CharField(label='Contraseña', widget=forms.PasswordInput)
    password2 = forms.CharField(label='Confirmar contraseña', widget=forms.PasswordInput)

    placeholders = {
        'nombre': 'Nombre y apellidos',
        'correo': 'nombre@correo.com',
        'telefono': '10 dígitos, ej. 4921234567',
        'matricula': '8 dígitos, ej. 20240001',
    }

    def clean_nombre(self):
        nombre = self.cleaned_data['nombre'].strip()
        if len(nombre) < 3:
            raise forms.ValidationError('El nombre debe tener al menos 3 caracteres.')
        return nombre

    def clean_correo(self):
        correo = self.cleaned_data['correo'].strip().lower()
        if (
            User.objects.filter(username__iexact=correo).exists()
            or Alumno.objects.filter(correo__iexact=correo).exists()
            or Instructor.objects.filter(correo__iexact=correo).exists()
        ):
            raise forms.ValidationError('Ya existe una cuenta con este correo.')
        return correo

    def clean_matricula(self):
        return self.cleaned_data.get('matricula', '').strip().upper()

    def clean(self):
        cleaned_data = super().clean()

        # La matrícula es obligatoria y única solo para alumnos
        if cleaned_data.get('tipo') == 'alumno':
            matricula = cleaned_data.get('matricula')
            if not matricula:
                self.add_error('matricula', 'La matrícula es obligatoria para los alumnos.')
            elif Alumno.objects.filter(matricula__iexact=matricula).exists():
                self.add_error('matricula', 'Ya existe un alumno con esta matrícula.')

        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        if password1 and password2:
            if password1 != password2:
                self.add_error('password2', 'Las contraseñas no coinciden.')
            else:
                try:
                    validate_password(password1)
                except ValidationError as error:
                    self.add_error('password1', error)
        return cleaned_data

    @transaction.atomic
    def save(self):
        """Crea el usuario y su perfil (alumno o instructor)."""
        datos = self.cleaned_data
        user = User.objects.create_user(
            username=datos['correo'],
            email=datos['correo'],
            password=datos['password1'],
            first_name=datos['nombre'],
        )
        if datos['tipo'] == 'alumno':
            Alumno.objects.create(
                user=user,
                nombre=datos['nombre'],
                correo=datos['correo'],
                matricula=datos['matricula'],
                telefono=datos['telefono'],
            )
        else:
            Instructor.objects.create(
                user=user,
                nombre=datos['nombre'],
                correo=datos['correo'],
                telefono=datos['telefono'],
            )
        return user


class CambioPasswordForm(BootstrapMixin, PasswordChangeForm):
    def clean_new_password1(self):
        nueva = self.cleaned_data.get('new_password1')
        if nueva and self.user.check_password(nueva):
            raise forms.ValidationError('La nueva contraseña debe ser distinta a la actual.')
        return nueva


# ---------- Instructores, alumnos y cursos (administrador) ----------

class NombreMinimoMixin:
    """RF13: el nombre no puede tener menos de 3 caracteres."""

    def clean_nombre(self):
        nombre = self.cleaned_data['nombre'].strip()
        if len(nombre) < 3:
            raise forms.ValidationError('El nombre debe tener al menos 3 caracteres.')
        return nombre


class CuentaUsuarioMixin:
    """
    Mantiene sincronizada la cuenta de usuario con el perfil (alumno o instructor).
    Si el perfil no tiene cuenta, la crea con una contraseña inicial que
    obliga a cambiarla en el primer inicio de sesión.
    """

    def password_inicial(self, perfil):
        raise NotImplementedError

    def clean_correo(self):
        correo = self.cleaned_data['correo'].strip().lower()
        usuarios = User.objects.filter(username__iexact=correo)
        if self.instance.user_id:
            usuarios = usuarios.exclude(pk=self.instance.user_id)
        if usuarios.exists():
            raise forms.ValidationError('Ya existe una cuenta con este correo.')
        return correo

    @transaction.atomic
    def save(self, commit=True):
        perfil = super().save(commit=True)
        if perfil.user_id is None:
            user = User.objects.create_user(
                username=perfil.correo,
                email=perfil.correo,
                password=self.password_inicial(perfil),
                first_name=perfil.nombre,
            )
            perfil.user = user
            perfil.debe_cambiar_password = True
            perfil.save(update_fields=['user', 'debe_cambiar_password'])
        else:
            user = perfil.user
            user.username = perfil.correo
            user.email = perfil.correo
            user.first_name = perfil.nombre
            user.save()
        return perfil


class InstructorForm(BootstrapMixin, NombreMinimoMixin, CuentaUsuarioMixin, forms.ModelForm):
    password_temporal = forms.CharField(
        required=False,
        label='Contraseña temporal',
        widget=forms.PasswordInput,
        help_text='El instructor deberá cambiarla en su primer inicio de sesión.',
    )

    class Meta:
        model = Instructor
        fields = ['nombre', 'correo', 'especialidad', 'telefono']
    
    placeholders = {
        'nombre': 'Nombre y apellidos',
        'correo': 'nombre@correo.com',
        'telefono': '10 dígitos, ej. 4921234567',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo se pide la contraseña si el instructor aún no tiene cuenta
        if self.instance.user_id:
            del self.fields['password_temporal']

    def clean_password_temporal(self):
        password = self.cleaned_data.get('password_temporal')
        if not password:
            raise forms.ValidationError('Indica una contraseña temporal para la cuenta del instructor.')
        try:
            validate_password(password)
        except ValidationError as error:
            raise forms.ValidationError(error.messages)
        return password

    def password_inicial(self, perfil):
        return self.cleaned_data['password_temporal']


class AlumnoForm(BootstrapMixin, NombreMinimoMixin, CuentaUsuarioMixin, forms.ModelForm):
    class Meta:
        model = Alumno
        fields = ['nombre', 'correo', 'matricula', 'telefono']

    placeholders = {
        'nombre': 'Nombre y apellidos',
        'correo': 'nombre@correo.com',
        'matricula': '8 dígitos, ej. 20240001',
        'telefono': '10 dígitos, ej. 4921234567',
    }

    def clean_matricula(self):
        return self.cleaned_data['matricula'].strip()

    def password_inicial(self, perfil):
        # La contraseña inicial del alumno es su matrícula
        return perfil.matricula


class CursoForm(BootstrapMixin, NombreMinimoMixin, forms.ModelForm):
    class Meta:
        model = Curso
        fields = [
            'nombre', 'descripcion', 'fecha_inicio', 'fecha_termino',
            'cupo_maximo', 'estado', 'instructor', 'imagen',
        ]
        labels = {
            'fecha_inicio': 'Fecha de inicio',
            'fecha_termino': 'Fecha de término',
            'cupo_maximo': 'Cupo máximo',
        }
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 3}),
            'fecha_inicio': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'fecha_termino': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }

    def clean_imagen(self):
        imagen = self.cleaned_data.get('imagen')
        # Solo se valida el tamaño si se subió un archivo nuevo
        if imagen and 'imagen' in self.changed_data and imagen.size > 2 * 1024 * 1024:
            raise forms.ValidationError('La imagen no debe superar 2 MB.')
        return imagen


class EvidenciaForm(BootstrapMixin, forms.ModelForm):
    """RF10: el alumno sube un archivo como evidencia de su inscripción."""
    EXTENSIONES_PERMITIDAS = ('.pdf', '.jpg', '.jpeg', '.png')
    TAMANO_MAXIMO = 3 * 1024 * 1024  # 3 MB

    class Meta:
        model = Inscripcion
        fields = ['evidencia']
        labels = {'evidencia': 'Archivo de evidencia'}
        widgets = {'evidencia': forms.FileInput}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        campo = self.fields['evidencia']
        campo.required = True
        campo.help_text = 'Formatos permitidos: PDF, JPG o PNG. Máximo 3 MB.'
        campo.widget.attrs['accept'] = '.pdf,.jpg,.jpeg,.png'

    def clean_evidencia(self):
        archivo = self.cleaned_data['evidencia']
        # Solo se valida si se subió un archivo nuevo
        if 'evidencia' in self.changed_data:
            extension = os.path.splitext(archivo.name)[1].lower()
            if extension not in self.EXTENSIONES_PERMITIDAS:
                raise forms.ValidationError('Solo se permiten archivos PDF, JPG o PNG.')
            if archivo.size > self.TAMANO_MAXIMO:
                raise forms.ValidationError('El archivo no debe superar 3 MB.')
        return archivo

    def save(self, commit=True):
        anterior = None
        if self.instance.pk and 'evidencia' in self.changed_data:
            anterior = Inscripcion.objects.get(pk=self.instance.pk).evidencia
        inscripcion = super().save(commit)
        # Si se reemplazó el archivo, se borra el anterior del disco
        if anterior and anterior.name != inscripcion.evidencia.name:
            anterior.delete(save=False)
        return inscripcion

class PerfilBaseForm(BootstrapMixin, NombreMinimoMixin, forms.ModelForm):
    """El usuario edita sus propios datos. Correo y matrícula no se pueden editar."""
    placeholders = {
        'nombre': 'Nombre y apellidos',
        'telefono': '10 dígitos, ej. 4921234567',
    }

    def save(self, commit=True):
        perfil = super().save(commit)
        # Mantiene sincronizado el nombre que se muestra en la barra de navegación
        if commit and perfil.user_id:
            perfil.user.first_name = perfil.nombre
            perfil.user.save(update_fields=['first_name'])
        return perfil


class PerfilAlumnoForm(PerfilBaseForm):
    class Meta:
        model = Alumno
        fields = ['nombre', 'telefono']


class PerfilInstructorForm(PerfilBaseForm):
    class Meta:
        model = Instructor
        fields = ['nombre', 'especialidad', 'telefono']

class InscripcionAdminForm(BootstrapMixin, forms.Form):
    """El administrador inscribe a un alumno en un curso."""
    alumno = forms.ModelChoiceField(queryset=Alumno.objects.all(), label='Alumno')
    curso = forms.ModelChoiceField(queryset=Curso.objects.all(), label='Curso')