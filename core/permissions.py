from rest_framework.permissions import SAFE_METHODS, BasePermission

from .mixins import es_admin


class PasswordActualizada(BasePermission):
    """Bloquea a quien todavía no cambió su contraseña inicial."""
    message = 'Debes cambiar tu contraseña inicial desde la aplicación web antes de usar la API.'

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return True  # los demás permisos se encargan de los anónimos
        perfil = getattr(user, 'alumno', None) or getattr(user, 'instructor', None)
        return not (perfil and perfil.debe_cambiar_password)


class EsAdministrador(BasePermission):
    message = 'Solo los administradores pueden realizar esta acción.'

    def has_permission(self, request, view):
        return es_admin(request.user)


class LecturaPublicaEscrituraAdmin(BasePermission):
    """Cualquiera puede consultar; solo un administrador puede modificar."""
    message = 'Solo los administradores pueden realizar esta acción.'

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or es_admin(request.user)