from django.db import transaction

from .models import Curso, Inscripcion


class InscripcionError(Exception):
    """Se lanza cuando una regla de negocio impide inscribir o cancelar."""


@transaction.atomic
def inscribir_alumno(alumno, curso_id):
    """Inscribe a un alumno en un curso aplicando las reglas de negocio."""
    # select_for_update bloquea el curso mientras se valida el cupo
    curso = Curso.objects.select_for_update().get(pk=curso_id)

    if curso.estado == Curso.Estado.CANCELADO:
        raise InscripcionError('El curso está cancelado y no acepta nuevas inscripciones.')
    if curso.estado == Curso.Estado.CERRADO:
        raise InscripcionError('El curso está cerrado y no acepta nuevas inscripciones.')

    inscripcion = Inscripcion.objects.filter(alumno=alumno, curso=curso).first()
    if inscripcion and inscripcion.estado == Inscripcion.Estado.ACTIVA:
        raise InscripcionError('El alumno ya está inscrito en este curso.')

    if not curso.tiene_cupo:
        raise InscripcionError('El curso alcanzó su cupo máximo.')

    if inscripcion:
        # Tenía una inscripción cancelada: se reactiva
        inscripcion.estado = Inscripcion.Estado.ACTIVA
        inscripcion.save(update_fields=['estado'])
    else:
        inscripcion = Inscripcion.objects.create(alumno=alumno, curso=curso)
    return inscripcion


def cancelar_inscripcion(inscripcion):
    """Cancela una inscripción activa y libera su lugar en el cupo."""
    if inscripcion.estado == Inscripcion.Estado.CANCELADA:
        raise InscripcionError('La inscripción ya está cancelada.')
    inscripcion.estado = Inscripcion.Estado.CANCELADA
    inscripcion.save(update_fields=['estado'])
    return inscripcion