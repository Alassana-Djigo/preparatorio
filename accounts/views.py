from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import FormView

from .forms import EntrarForm, NovaPalavraPasseForm, RegistoForm


class RegistoView(FormView):
    template_name = "accounts/registo.html"
    form_class = RegistoForm
    success_url = reverse_lazy("home")

    def dispatch(self, request, *args, **kwargs):
        if not getattr(settings, "REGISTRATION_OPEN", False):
            estado = 403 if request.method == "POST" else 200
            return render(request, "accounts/registo_fechado.html", status=estado)
        if request.user.is_authenticated:
            return redirect("home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        utilizador = form.save()
        login(self.request, utilizador)
        messages.success(self.request, "Conta criada. Bem-vindo ao Preparatório.")
        return super().form_valid(form)


class EntrarView(LoginView):
    template_name = "accounts/entrar.html"
    authentication_form = EntrarForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        resposta = super().form_valid(form)
        messages.success(self.request, f"Bem-vindo de volta, {form.get_user().get_username()}.")
        return resposta


class SairView(LogoutView):
    """Só aceita POST (o Django não termina a sessão com um simples GET)."""

    def post(self, request, *args, **kwargs):
        resposta = super().post(request, *args, **kwargs)
        messages.success(request, "Sessão terminada.")
        return resposta


class RecuperacaoAtivaMixin:
    """Só deixa usar a recuperação da palavra-passe quando ela está ativa (ADR 0011)."""

    def dispatch(self, request, *args, **kwargs):
        if not getattr(settings, "PASSWORD_RESET_ENABLED", False):
            estado = 403 if request.method == "POST" else 200
            return render(request, "accounts/recuperar_indisponivel.html", status=estado)
        return super().dispatch(request, *args, **kwargs)


class RecuperarView(RecuperacaoAtivaMixin, PasswordResetView):
    template_name = "accounts/recuperar.html"
    email_template_name = "accounts/emails/recuperar_corpo.txt"
    subject_template_name = "accounts/emails/recuperar_assunto.txt"
    success_url = reverse_lazy("recuperar_enviado")


class RecuperarEnviadoView(RecuperacaoAtivaMixin, PasswordResetDoneView):
    template_name = "accounts/recuperar_enviado.html"


class RecuperarConfirmarView(RecuperacaoAtivaMixin, PasswordResetConfirmView):
    template_name = "accounts/recuperar_confirmar.html"
    form_class = NovaPalavraPasseForm
    success_url = reverse_lazy("recuperar_concluido")


class RecuperarConcluidoView(RecuperacaoAtivaMixin, PasswordResetCompleteView):
    template_name = "accounts/recuperar_concluido.html"
