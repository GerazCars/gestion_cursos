import re

from django.core.exceptions import ValidationError

# Se usa [0-9] y no \d, porque \d también acepta dígitos de otros alfabetos
TELEFONO_RE = re.compile(r'[0-9]{10}')
MATRICULA_RE = re.compile(r'[0-9]{8}')
CORREO_RE = re.compile(
    r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}'
)
# Extensiones de correo aceptadas (ajústalas a las que necesites)
EXTENSIONES_CORREO = {'com', 'mx', 'edu', 'org', 'net', 'gob'}


def validar_telefono(valor):
    if not TELEFONO_RE.fullmatch(valor):
        raise ValidationError('El teléfono debe tener exactamente 10 dígitos numéricos.')


def validar_matricula(valor):
    if not MATRICULA_RE.fullmatch(valor):
        raise ValidationError('La matrícula debe tener exactamente 8 dígitos numéricos.')


def validar_correo(valor):
    if '..' in valor or not CORREO_RE.fullmatch(valor):
        raise ValidationError(
            'Ingresa un correo válido con el formato nombre@dominio.com.'
        )
    extension = valor.rsplit('.', 1)[-1].lower()
    if extension not in EXTENSIONES_CORREO:
        raise ValidationError(
            'La extensión del correo no es válida. Revisa que esté bien escrito.'
        )