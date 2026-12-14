from django.conf import settings


def registo_aberto(request):
    """Diz aos modelos (templates) se o registo de estudantes está aberto (ADR 0011)."""
    return {"registration_open": getattr(settings, "REGISTRATION_OPEN", False)}


def recuperacao_ativa(request):
    """Diz aos modelos (templates) se a recuperação da palavra-passe está ativa (ADR 0011)."""
    return {"password_reset_enabled": getattr(settings, "PASSWORD_RESET_ENABLED", False)}
