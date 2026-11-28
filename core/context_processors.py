from django.conf import settings


def modo_demonstracao(request):
    """Diz aos modelos (templates) se a demonstração está ligada (ADR 0009)."""
    return {"show_demo_data": getattr(settings, "SHOW_DEMO_DATA", False)}
