from django.contrib import admin

from .models import Alumno, Curso, Inscripcion, Instructor


@admin.register(Instructor)
class InstructorAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'correo', 'especialidad')
    search_fields = ('nombre', 'correo')


@admin.register(Alumno)
class AlumnoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'matricula', 'correo')
    search_fields = ('nombre', 'matricula', 'correo')


@admin.register(Curso)
class CursoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'instructor', 'fecha_inicio', 'cupo_maximo', 'estado')
    list_filter = ('estado', 'instructor')
    search_fields = ('nombre',)


@admin.register(Inscripcion)
class InscripcionAdmin(admin.ModelAdmin):
    list_display = ('alumno', 'curso', 'estado', 'fecha_inscripcion')
    list_filter = ('estado', 'curso')