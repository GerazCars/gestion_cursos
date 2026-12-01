from rest_framework import filters, mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .mixins import es_admin
from .models import Alumno, Curso, Inscripcion
from .permissions import EsAdministrador, LecturaPublicaEscrituraAdmin, PasswordActualizada
from .serializers import AlumnoSerializer, CursoSerializer, InscripcionSerializer
from .services import InscripcionError, cancelar_inscripcion, inscribir_alumno


class CursoViewSet(viewsets.ModelViewSet):
    """CRUD de cursos. Lectura pública; escritura solo para administradores."""
    serializer_class = CursoSerializer
    permission_classes = [PasswordActualizada, LecturaPublicaEscrituraAdmin]
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombre', 'instructor__nombre']

    def get_queryset(self):
        queryset = Curso.objects.select_related('instructor')
        estado = self.request.query_params.get('estado')
        if estado in Curso.Estado.values:
            queryset = queryset.filter(estado=estado)
        return queryset


class AlumnoViewSet(viewsets.ReadOnlyModelViewSet):
    """Consulta de alumnos. Solo administradores."""
    queryset = Alumno.objects.all()
    serializer_class = AlumnoSerializer
    permission_classes = [PasswordActualizada, EsAdministrador]
    filter_backends = [filters.SearchFilter]
    search_fields = ['nombre', 'matricula', 'correo']


class InscripcionViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Inscripciones: cada rol ve solo lo que le corresponde.
    El administrador además puede inscribir a cualquier alumno, cambiar el estado y eliminar."""
    serializer_class = InscripcionSerializer
    permission_classes = [IsAuthenticated, PasswordActualizada]

    def get_queryset(self):
        user = self.request.user
        queryset = Inscripcion.objects.select_related('alumno', 'curso')
        if es_admin(user):
            return queryset
        instructor = getattr(user, 'instructor', None)
        if instructor is not None:
            return queryset.filter(curso__instructor=instructor)
        alumno = getattr(user, 'alumno', None)
        if alumno is not None:
            return queryset.filter(alumno=alumno)
        return queryset.none()

    def _alumno_para_inscribir(self, request):
        """Admin: el alumno viene en el cuerpo. Alumno: siempre es él mismo."""
        if es_admin(request.user):
            alumno_id = request.data.get('alumno')
            if not alumno_id:
                raise ValidationError(
                    {'alumno': ['Este campo es obligatorio para los administradores.']}
                )
            try:
                return Alumno.objects.get(pk=alumno_id)
            except (Alumno.DoesNotExist, ValueError, TypeError):
                raise ValidationError({'alumno': ['El alumno no existe.']})
        alumno = getattr(request.user, 'alumno', None)
        if alumno is None:
            raise PermissionDenied('Solo los alumnos pueden inscribirse a un curso.')
        return alumno

    def create(self, request, *args, **kwargs):
        """Inscribe a un alumno en un curso aplicando las reglas de negocio."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        alumno = self._alumno_para_inscribir(request)

        try:
            inscripcion = inscribir_alumno(alumno, serializer.validated_data['curso'].pk)
        except InscripcionError as error:
            raise ValidationError({'detalle': [str(error)]})

        return Response(self.get_serializer(inscripcion).data, status=201)

    def partial_update(self, request, *args, **kwargs):
        """Solo administradores: cambia el estado (activa o cancelada)."""
        if not es_admin(request.user):
            raise PermissionDenied('Solo los administradores pueden modificar inscripciones.')
        inscripcion = self.get_object()
        nuevo_estado = request.data.get('estado')
        if nuevo_estado not in Inscripcion.Estado.values:
            raise ValidationError({'estado': ['Indica "activa" o "cancelada".']})
        try:
            if nuevo_estado == Inscripcion.Estado.CANCELADA:
                cancelar_inscripcion(inscripcion)
            else:
                # Reactivar vuelve a aplicar todas las reglas
                inscribir_alumno(inscripcion.alumno, inscripcion.curso_id)
        except InscripcionError as error:
            raise ValidationError({'detalle': [str(error)]})
        inscripcion.refresh_from_db()
        return Response(self.get_serializer(inscripcion).data)

    def destroy(self, request, *args, **kwargs):
        """Solo administradores: elimina la inscripción y su archivo de evidencia."""
        if not es_admin(request.user):
            raise PermissionDenied('Solo los administradores pueden eliminar inscripciones.')
        inscripcion = self.get_object()
        evidencia = inscripcion.evidencia
        inscripcion.delete()
        if evidencia:
            evidencia.delete(save=False)
        return Response(status=204)

    @action(detail=True, methods=['post'])
    def cancelar(self, request, pk=None):
        """El alumno cancela su propia inscripción."""
        inscripcion = self.get_object()
        if inscripcion.alumno.user_id != request.user.pk:
            raise PermissionDenied('Solo el alumno puede cancelar su propia inscripción.')
        try:
            cancelar_inscripcion(inscripcion)
        except InscripcionError as error:
            raise ValidationError({'detalle': [str(error)]})
        return Response(self.get_serializer(inscripcion).data)