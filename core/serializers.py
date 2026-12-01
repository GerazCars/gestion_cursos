import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Alumno, Curso, Inscripcion


class CursoSerializer(serializers.ModelSerializer):
    instructor_nombre = serializers.CharField(source='instructor.nombre', read_only=True)
    inscritos = serializers.IntegerField(read_only=True)
    cupo_disponible = serializers.IntegerField(read_only=True)

    class Meta:
        model = Curso
        fields = [
            'id', 'nombre', 'descripcion', 'fecha_inicio', 'fecha_termino',
            'cupo_maximo', 'estado', 'instructor', 'instructor_nombre',
            'imagen', 'inscritos', 'cupo_disponible',
        ]

    def validate_nombre(self, value):
        value = value.strip()
        if len(value) < 3:
            raise serializers.ValidationError('El nombre debe tener al menos 3 caracteres.')
        return value

    def validate_imagen(self, value):
        if value and value.size > 2 * 1024 * 1024:
            raise serializers.ValidationError('La imagen no debe superar 2 MB.')
        return value

    def validate(self, attrs):
        # Reutiliza Curso.clean(): fechas y cupo. Una sola regla para web, admin y API
        instance = copy.copy(self.instance) if self.instance else Curso()
        for campo, valor in attrs.items():
            setattr(instance, campo, valor)
        try:
            instance.clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict if hasattr(exc, 'error_dict') else exc.messages
            )
        return attrs


class AlumnoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Alumno
        fields = ['id', 'nombre', 'correo', 'matricula', 'telefono', 'fecha_registro']
        read_only_fields = fields


class InscripcionSerializer(serializers.ModelSerializer):
    alumno_nombre = serializers.CharField(source='alumno.nombre', read_only=True)
    curso_nombre = serializers.CharField(source='curso.nombre', read_only=True)
    tiene_evidencia = serializers.SerializerMethodField()

    class Meta:
        model = Inscripcion
        fields = [
            'id', 'alumno', 'alumno_nombre', 'curso', 'curso_nombre',
            'estado', 'fecha_inscripcion', 'tiene_evidencia',
        ]
        read_only_fields = ['alumno', 'estado', 'fecha_inscripcion']
        # El duplicado lo valida core/services.py, con su propio mensaje
        validators = []

    def get_tiene_evidencia(self, obj):
        return bool(obj.evidencia)