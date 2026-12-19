from collections import defaultdict

from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView

from academics.models import Institution, Subject
from content.models import Syllabus, Topic


def disciplinas_publicas():
    """As disciplinas com pelo menos um tópico que o estudante pode ver."""
    return Subject.objects.filter(topics__in=Topic.objects.public()).distinct()


def agrupar_por_classe(topicos):
    """Organiza os tópicos por classe e numera-os pela ordem (1, 1.1, 1.2, 2, ...).

    A numeração mostrada é nossa e vem da ordem. A numeração oficial fica guardada nos itens do
    programa, e pode ter gralhas (o documento da UAN numera um subtópico do tópico 4 como 3.5).
    """
    todos = list(topicos)
    filhos = defaultdict(list)
    for topico in todos:
        if topico.parent_id:
            filhos[topico.parent_id].append(topico)

    por_classe = defaultdict(list)
    numero = 0
    for topico in todos:
        if topico.parent_id:
            continue
        numero += 1
        subtopicos = [
            {"numero": f"{numero}.{ordem}", "topico": filho}
            for ordem, filho in enumerate(filhos[topico.id], start=1)
        ]
        por_classe[topico.grade or 0].append(
            {"numero": str(numero), "topico": topico, "subtopicos": subtopicos}
        )

    return [
        {
            "titulo": Topic.Grade(classe).label if classe else "Outros tópicos",
            "topicos": por_classe[classe],
        }
        for classe in sorted(por_classe)
    ]


class AreaView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/area.html"

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["instituicoes"] = Institution.objects.public()
        contexto["disciplinas"] = disciplinas_publicas()
        return contexto


class DisciplinaView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/disciplina.html"

    def get_context_data(self, pk, **kwargs):
        contexto = super().get_context_data(**kwargs)
        disciplina = get_object_or_404(disciplinas_publicas(), pk=pk)
        contexto["disciplina"] = disciplina
        contexto["classes"] = agrupar_por_classe(Topic.objects.public().filter(subject=disciplina))
        contexto["programas"] = (
            Syllabus.objects.public()
            .filter(items__topic__subject=disciplina)
            .distinct()
            .select_related("admission_cycle__institution", "source")
        )
        return contexto
