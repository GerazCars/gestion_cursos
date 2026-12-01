from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from core.models import Alumno, Curso, Inscripcion, Instructor

User = get_user_model()

# Contraseñas de DEMOSTRACIÓN. No usar en un entorno real.
PASSWORD_ADMIN = 'Admin#2026ok'
PASSWORD_USUARIOS = 'Cursos#2026ok'

INSTRUCTORES = [
    {'nombre': 'Iván Instructor', 'correo': 'ivan@correo.com',
     'especialidad': 'Programación', 'telefono': '4921000001'},
    {'nombre': 'Olga Instructora', 'correo': 'olga@correo.com',
     'especialidad': 'Bases de datos', 'telefono': '4921000002'},
]

ALUMNOS = [
    {'nombre': 'Ana Prueba', 'correo': 'ana@correo.com',
     'matricula': '20240001', 'telefono': '4922000001'},
    {'nombre': 'Beto Prueba', 'correo': 'beto@correo.com',
     'matricula': '20240002', 'telefono': '4922000002'},
    {'nombre': 'Carla Prueba', 'correo': 'carla@correo.com',
     'matricula': '20240003', 'telefono': ''},
    {'nombre': 'Diego Prueba', 'correo': 'diego@correo.com',
     'matricula': '20240004', 'telefono': '4922000004'},
]

# (nombre, instructor, estado, cupo, días hasta el inicio, duración en días)
CURSOS = [
    ('Python Básico', 'ivan@correo.com', 'activo', 5, 7, 30),
    ('Python Avanzado', 'olga@correo.com', 'activo', 1, 14, 45),
    ('Diseño Web', 'ivan@correo.com', 'cerrado', 10, -10, 30),
    ('Bases de Datos', 'olga@correo.com', 'cancelado', 10, 30, 30),
]

# (alumno, curso, estado)
INSCRIPCIONES = [
    ('ana@correo.com', 'Python Avanzado', 'activa'),   # deja el curso lleno
    ('beto@correo.com', 'Python Básico', 'activa'),
    ('carla@correo.com', 'Python Básico', 'activa'),
    ('diego@correo.com', 'Python Básico', 'cancelada'),
    ('diego@correo.com', 'Diseño Web', 'activa'),
]


class Command(BaseCommand):
    help = 'Carga datos de ejemplo (admin, instructores, alumnos, cursos e inscripciones).'

    @transaction.atomic
    def handle(self, *args, **options):
        hoy = date.today()
        nuevos = 0

        # Administrador
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@correo.com', PASSWORD_ADMIN)
            nuevos += 1
            self.stdout.write('  + Administrador creado')

        # Instructores
        instructores = {}
        for datos in INSTRUCTORES:
            user = self._usuario(datos['correo'], datos['nombre'])
            instructor, creado = Instructor.objects.get_or_create(
                correo=datos['correo'],
                defaults={
                    'user': user,
                    'nombre': datos['nombre'],
                    'especialidad': datos['especialidad'],
                    'telefono': datos['telefono'],
                },
            )
            instructores[datos['correo']] = instructor
            nuevos += creado
            self._reportar('Instructor', datos['nombre'], creado)

        # Alumnos
        alumnos = {}
        for datos in ALUMNOS:
            user = self._usuario(datos['correo'], datos['nombre'])
            alumno, creado = Alumno.objects.get_or_create(
                correo=datos['correo'],
                defaults={
                    'user': user,
                    'nombre': datos['nombre'],
                    'matricula': datos['matricula'],
                    'telefono': datos['telefono'],
                },
            )
            alumnos[datos['correo']] = alumno
            nuevos += creado
            self._reportar('Alumno', datos['nombre'], creado)

        # Cursos
        cursos = {}
        for nombre, correo_instructor, estado, cupo, dias_inicio, duracion in CURSOS:
            inicio = hoy + timedelta(days=dias_inicio)
            curso, creado = Curso.objects.get_or_create(
                nombre=nombre,
                defaults={
                    'descripcion': f'Curso de ejemplo: {nombre}.',
                    'fecha_inicio': inicio,
                    'fecha_termino': inicio + timedelta(days=duracion),
                    'cupo_maximo': cupo,
                    'estado': estado,
                    'instructor': instructores[correo_instructor],
                },
            )
            cursos[nombre] = curso
            nuevos += creado
            self._reportar('Curso', nombre, creado)

        # Inscripciones
        for correo_alumno, nombre_curso, estado in INSCRIPCIONES:
            _, creada = Inscripcion.objects.get_or_create(
                alumno=alumnos[correo_alumno],
                curso=cursos[nombre_curso],
                defaults={'estado': estado},
            )
            nuevos += creada
            self._reportar('Inscripción', f'{correo_alumno} → {nombre_curso}', creada)

        self._resumen(nuevos)

    def _usuario(self, correo, nombre):
        """Obtiene o crea la cuenta (usuario = correo) con la contraseña de demostración."""
        user, creado = User.objects.get_or_create(
            username=correo,
            defaults={'email': correo, 'first_name': nombre},
        )
        # Se asigna si la cuenta es nueva o si quedó sin contraseña
        if creado or not user.password:
            user.set_password(PASSWORD_USUARIOS)
            user.save()
        return user

    def _reportar(self, tipo, nombre, creado):
        if creado:
            self.stdout.write(f'  + {tipo}: {nombre}')

    def _resumen(self, nuevos):
        if nuevos == 0:
            self.stdout.write(self.style.WARNING('Los datos de ejemplo ya existían. No se creó nada.'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Listo: se crearon {nuevos} registros.'))
        self.stdout.write('\nCuentas de demostración:')
        self.stdout.write(f'  Administrador : admin / {PASSWORD_ADMIN}')
        self.stdout.write(f'  Demás cuentas : correo / {PASSWORD_USUARIOS}')
        self.stdout.write('  Ejemplos      : ana@correo.com (alumna), ivan@correo.com (instructor)')