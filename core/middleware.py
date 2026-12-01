from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse


class CambioPasswordObligatorioMiddleware:
    """Obliga a cambiar la contraseña inicial antes de usar el sistema."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = request.user
        if user.is_authenticated:
            perfil = getattr(user, 'alumno', None) or getattr(user, 'instructor', None)
            if perfil and perfil.debe_cambiar_password:
                permitidas = (reverse('cambiar_password'), reverse('logout'))
                if request.path not in permitidas:
                    messages.warning(
                        request,
                        'Por seguridad, debes cambiar tu contraseña antes de continuar.',
                    )
                    return redirect('cambiar_password')
        return self.get_response(request)