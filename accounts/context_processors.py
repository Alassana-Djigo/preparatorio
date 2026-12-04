from django.conf import settings


def registo_aberto(request):
    """Diz aos modelos (templates) se o registo de estudantes está aberto (ADR 0011)."""
    return {"registration_open": getattr(settings, "REGISTRATION_OPEN", False)}
