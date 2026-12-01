from rest_framework.routers import DefaultRouter

from .api_views import AlumnoViewSet, CursoViewSet, InscripcionViewSet

router = DefaultRouter()
router.register('cursos', CursoViewSet, basename='api-curso')
router.register('alumnos', AlumnoViewSet, basename='api-alumno')
router.register('inscripciones', InscripcionViewSet, basename='api-inscripcion')

urlpatterns = router.urls