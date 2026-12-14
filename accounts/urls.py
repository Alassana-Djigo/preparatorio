from django.urls import path

from .views import (
    EntrarView,
    RecuperarConcluidoView,
    RecuperarConfirmarView,
    RecuperarEnviadoView,
    RecuperarView,
    RegistoView,
    SairView,
)

urlpatterns = [
    path("entrar/", EntrarView.as_view(), name="entrar"),
    path("sair/", SairView.as_view(), name="sair"),
    path("registo/", RegistoView.as_view(), name="registo"),
    path("recuperar/", RecuperarView.as_view(), name="recuperar"),
    path("recuperar/enviado/", RecuperarEnviadoView.as_view(), name="recuperar_enviado"),
    path("recuperar/concluido/", RecuperarConcluidoView.as_view(), name="recuperar_concluido"),
    path(
        "recuperar/<uidb64>/<token>/",
        RecuperarConfirmarView.as_view(),
        name="recuperar_confirmar",
    ),
]
