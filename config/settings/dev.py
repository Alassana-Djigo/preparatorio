"""Configuração para desenvolvimento local."""

from .base import *  # noqa: F401,F403

# No desenvolvimento vemos os dados de demonstração (ADR 0009).
SHOW_DEMO_DATA = True

# No desenvolvimento o registo está aberto (ADR 0011).
REGISTRATION_OPEN = True

# No desenvolvimento a recuperação da palavra-passe está ativa (ADR 0011).
PASSWORD_RESET_ENABLED = True
