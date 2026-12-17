from django.contrib.auth.password_validation import MinimumLengthValidator
from django.core.exceptions import ValidationError


class MinimumLengthPt(MinimumLengthValidator):
    """Igual ao do Django, mas com a mensagem em português (a do Django vem em inglês)."""

    def validate(self, password, user=None):
        if len(password) < self.min_length:
            raise ValidationError(
                "Esta palavra-passe é muito curta: precisa de pelo menos "
                f"{self.min_length} caracteres.",
                code="password_too_short",
                params={"min_length": self.min_length},
            )

    def get_help_text(self):
        return f"A palavra-passe deve ter pelo menos {self.min_length} caracteres."
