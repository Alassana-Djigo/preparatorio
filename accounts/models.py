from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class User(AbstractUser):
    """Utilizador da plataforma. Ver docs/adr/0005-modelo-de-utilizador-personalizado.md."""

    class Meta(AbstractUser.Meta):
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                condition=~models.Q(email=""),
                name="accounts_user_unique_email_ignore_case",
                violation_error_message="Já existe uma conta com este email.",
            ),
        ]
