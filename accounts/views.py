from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import FormView

from .forms import RegistoForm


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
