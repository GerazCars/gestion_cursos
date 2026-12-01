from django.contrib import messages
from django.contrib.auth.mixins import UserPassesTestMixin
from django.db.models import ProtectedError
from django.shortcuts import redirect


def es_admin(user):
    """Administrador = superusuario o staff."""
    return user.is_authenticated and (user.is_staff or user.is_superuser)


class AdminRequiredMixin(UserPassesTestMixin):
    """Solo administradores. Visitantes van al login; los demás, al inicio con aviso."""

    def test_func(self):
        return es_admin(self.request.user)

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()  # redirige al login
        messages.error(self.request, 'No tienes permiso para realizar esta acción.')
        return redirect('home')


class TituloMixin:
    """Pasa el título y la URL de cancelar a los templates genéricos."""
    titulo = ''

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['titulo'] = self.titulo
        context['cancelar_url'] = self.success_url
        return context
    
    def form_invalid(self, form):
        messages.error(self.request, 'No se pudo guardar. Revisa los campos marcados.')
        return super().form_invalid(form)


class EliminarConMensajeMixin:
    """Para DeleteView: mensaje de éxito, manejo de objetos protegidos
    y eliminación de la cuenta de usuario asociada (alumno o instructor)."""
    mensaje_exito = 'Registro eliminado correctamente.'
    mensaje_protegido = 'No se puede eliminar porque tiene registros relacionados.'

    def form_valid(self, form):
        user = getattr(self.object, 'user', None)
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(self.request, self.mensaje_protegido)
            return redirect(self.get_success_url())
        # Nunca se borra una cuenta de administrador
        if user and not (user.is_staff or user.is_superuser):
            user.delete()
        messages.success(self.request, self.mensaje_exito)
        return response
    
class AdminOInstructorDelCursoMixin(UserPassesTestMixin):
    """Permite el acceso a administradores o al instructor que imparte el curso.
    La vista debe ser un DetailView de Curso."""

    def test_func(self):
        user = self.request.user
        if es_admin(user):
            return True
        instructor = getattr(user, 'instructor', None)
        return instructor is not None and self.get_object().instructor_id == instructor.pk

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return super().handle_no_permission()  # redirige al login
        messages.error(self.request, 'No tienes permiso para realizar esta acción.')
        return redirect('home')