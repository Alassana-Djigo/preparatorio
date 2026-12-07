"""Configuração para testes automáticos."""

from .dev import *  # noqa: F401,F403

# Hash de palavras-passe rápido: só para os testes não gastarem tempo. Nunca fora daqui.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
