from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.core.exceptions import ValidationError
from .validators import validar_correo, validar_matricula, validar_telefono

class Instructor(models.Model):
    """Perfil de un instructor. Puede estar ligado a un usuario del sistema."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='instructor',
    )
    nombre = models.CharField(max_length=100)
    correo = models.EmailField(unique=True, validators=[validar_correo])
    especialidad = models.CharField(max_length=100, blank=True)
    telefono = models.CharField(max_length=10, blank=True, validators=[validar_telefono])
    debe_cambiar_password = models.BooleanField(default=False)
    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Alumno(models.Model):
    """Perfil de un alumno. Puede estar ligado a un usuario del sistema."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='alumno',
    )
    nombre = models.CharField(max_length=100)
    correo = models.EmailField(unique=True, validators=[validar_correo])
    matricula = models.CharField(max_length=8, unique=True, validators=[validar_matricula])
    telefono = models.CharField(max_length=10, blank=True, validators=[validar_telefono])
    debe_cambiar_password = models.BooleanField(default=False)
    fecha_registro = models.DateField(auto_now_add=True)

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return f'{self.nombre} ({self.matricula})'


class Curso(models.Model):
    """Curso o evento académico."""

    class Estado(models.TextChoices):
        ACTIVO = 'activo', 'Activo'
        CERRADO = 'cerrado', 'Cerrado'
        CANCELADO = 'cancelado', 'Cancelado'

    nombre = models.CharField(max_length=100)
    descripcion = models.TextField()
    fecha_inicio = models.DateField()
    fecha_termino = models.DateField()
    cupo_maximo = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    estado = models.CharField(
        max_length=10,
        choices=Estado.choices,
        default=Estado.ACTIVO,
    )
    instructor = models.ForeignKey(
        Instructor,
        on_delete=models.PROTECT,
        related_name='cursos',
    )
    imagen = models.ImageField(upload_to='cursos/', blank=True, null=True)
    alumnos = models.ManyToManyField(
        Alumno,
        through='Inscripcion',
        related_name='cursos',
        blank=True,
    )

    class Meta:
        ordering = ['fecha_inicio', 'nombre']

    def clean(self):
        super().clean()
        errores = {}
        if (
            self.fecha_inicio
            and self.fecha_termino
            and self.fecha_termino < self.fecha_inicio
        ):
            errores['fecha_termino'] = (
                'La fecha de término no puede ser anterior a la fecha de inicio.'
            )
        if self.pk and self.cupo_maximo is not None and self.cupo_maximo < self.inscritos:
            errores['cupo_maximo'] = (
                f'El cupo no puede ser menor que los alumnos ya inscritos ({self.inscritos}).'
            )
        if errores:
            raise ValidationError(errores)

    def __str__(self):
        return self.nombre

    @property
    def inscritos(self):
        """Número de inscripciones activas (las canceladas no ocupan lugar)."""
        return self.inscripciones.filter(estado=Inscripcion.Estado.ACTIVA).count()

    @property
    def cupo_disponible(self):
        return max(self.cupo_maximo - self.inscritos, 0)

    @property
    def tiene_cupo(self):
        return self.cupo_disponible > 0

    @property
    def acepta_inscripciones(self):
        """Un curso acepta inscripciones solo si está activo y tiene cupo."""
        return self.estado == self.Estado.ACTIVO and self.tiene_cupo



class Inscripcion(models.Model):
    """Relación entre un alumno y un curso."""

    class Estado(models.TextChoices):
        ACTIVA = 'activa', 'Activa'
        CANCELADA = 'cancelada', 'Cancelada'

    alumno = models.ForeignKey(
        Alumno,
        on_delete=models.CASCADE,
        related_name='inscripciones',
    )
    curso = models.ForeignKey(
        Curso,
        on_delete=models.CASCADE,
        related_name='inscripciones',
    )
    fecha_inscripcion = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(
        max_length=10,
        choices=Estado.choices,
        default=Estado.ACTIVA,
    )
    evidencia = models.FileField(upload_to='evidencias/', blank=True, null=True)

    class Meta:
        ordering = ['-fecha_inscripcion']
        constraints = [
            models.UniqueConstraint(
                fields=['alumno', 'curso'],
                name='inscripcion_unica_alumno_curso',
            ),
        ]

    def __str__(self):
        return f'{self.alumno.nombre} → {self.curso.nombre}'

    def clean(self):
        super().clean()
        if self.estado != self.Estado.ACTIVA or not self.curso_id:
            return
        # Solo se valida cuando la inscripción se crea o se reactiva
        if not self._state.adding:
            anterior = (
                Inscripcion.objects.filter(pk=self.pk)
                .values_list('estado', flat=True)
                .first()
            )
            if anterior == self.Estado.ACTIVA:
                return
        curso = self.curso
        if curso.estado == Curso.Estado.CANCELADO:
            raise ValidationError('El curso está cancelado y no acepta nuevas inscripciones.')
        if curso.estado == Curso.Estado.CERRADO:
            raise ValidationError('El curso está cerrado y no acepta nuevas inscripciones.')
        if not curso.tiene_cupo:
            raise ValidationError('El curso alcanzó su cupo máximo.')