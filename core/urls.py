from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),

    # Autenticación
    
    path('registro/', views.RegistroView.as_view(), name='registro'),
    path('login/', views.InicioSesionView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('cambiar-password/', views.CambiarPasswordView.as_view(), name='cambiar_password'),
    path('perfil/', views.PerfilView.as_view(), name='perfil'),
    # Cursos
    path('cursos/', views.CursoListView.as_view(), name='lista_cursos'),
    path('cursos/nuevo/', views.CursoCreateView.as_view(), name='crear_curso'),
    path('cursos/<int:pk>/', views.CursoDetailView.as_view(), name='detalle_curso'),
    path('cursos/<int:pk>/editar/', views.CursoUpdateView.as_view(), name='editar_curso'),
    path('cursos/<int:pk>/eliminar/', views.CursoDeleteView.as_view(), name='eliminar_curso'),

    # Instructores
    path('instructores/', views.InstructorListView.as_view(), name='lista_instructores'),
    path('instructores/nuevo/', views.InstructorCreateView.as_view(), name='crear_instructor'),
    path('instructores/<int:pk>/editar/', views.InstructorUpdateView.as_view(), name='editar_instructor'),
    path('instructores/<int:pk>/eliminar/', views.InstructorDeleteView.as_view(), name='eliminar_instructor'),

    # Alumnos
    path('alumnos/', views.AlumnoListView.as_view(), name='lista_alumnos'),
    path('alumnos/nuevo/', views.AlumnoCreateView.as_view(), name='crear_alumno'),
    path('alumnos/<int:pk>/editar/', views.AlumnoUpdateView.as_view(), name='editar_alumno'),
    path('alumnos/<int:pk>/eliminar/', views.AlumnoDeleteView.as_view(), name='eliminar_alumno'),

        # Inscripciones
    path('cursos/<int:pk>/inscribirse/', views.InscribirseView.as_view(), name='inscribirse'),
    path('cursos/<int:pk>/inscritos/', views.CursoInscritosView.as_view(), name='inscritos_curso'),
    path('inscripciones/<int:pk>/cancelar/', views.CancelarInscripcionView.as_view(), name='cancelar_inscripcion'),

    path('mis-inscripciones/', views.MisInscripcionesView.as_view(), name='mis_inscripciones'),
    path('mis-cursos/', views.MisCursosInstructorView.as_view(), name='mis_cursos_instructor'),
    path('inscripciones/<int:pk>/evidencia/', views.EvidenciaUpdateView.as_view(), name='subir_evidencia'),
    path('inscripciones/<int:pk>/evidencia/ver/', views.EvidenciaDescargaView.as_view(), name='ver_evidencia'),
    path('inscripciones/<int:pk>/evidencia/eliminar/', views.EvidenciaEliminarView.as_view(), name='eliminar_evidencia'),

    # Gestión de inscripciones (administrador)
    path('inscripciones/', views.InscripcionAdminListView.as_view(), name='lista_inscripciones'),
    path('inscripciones/nueva/', views.InscripcionAdminCreateView.as_view(), name='crear_inscripcion'),
    path('inscripciones/<int:pk>/cancelar-admin/',
         views.InscripcionAdminEstadoView.as_view(accion='cancelar'), name='admin_cancelar_inscripcion'),
    path('inscripciones/<int:pk>/reactivar/',
         views.InscripcionAdminEstadoView.as_view(accion='reactivar'), name='admin_reactivar_inscripcion'),
    path('inscripciones/<int:pk>/eliminar/', views.InscripcionAdminDeleteView.as_view(), name='eliminar_inscripcion'),

]