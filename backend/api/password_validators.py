"""Política de contraseñas del prototipo; se aplica también a changepassword."""
import string
import unicodedata
from django.core.exceptions import ValidationError


class ComplejidadPasswordValidator:
    def validate(self, password, user=None):
        faltan = []
        if len(password) < 8:
            faltan.append('8 caracteres como mínimo')
        if not any(c.isupper() for c in password):
            faltan.append('una mayúscula')
        if not any(c in string.digits for c in password):
            faltan.append('un número')
        if not any(unicodedata.category(c)[0] in ('P', 'S') for c in password):
            faltan.append('un símbolo especial')
        if faltan:
            raise ValidationError('La contraseña debe incluir: ' + ', '.join(faltan) + '.', code='password_complexity')

    def get_help_text(self):
        return 'Mínimo 8 caracteres, una mayúscula, un número y un símbolo especial.'
