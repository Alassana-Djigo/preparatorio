from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from academics.models import Institution


class AreaView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/area.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["instituicoes"] = Institution.objects.public()
        return contexto
