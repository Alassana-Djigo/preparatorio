"""Funções para criar dados de exemplo nos testes do módulo content."""

from academics.models import (
    AdmissionCycle,
    Institution,
    Origin,
    Source,
    VerificationStatus,
)
from content.models import Syllabus, Topic


def criar_fonte():
    return Source.objects.create(
        kind=Source.Kind.OFFICIAL_PROGRAM, title="Tópicos para o exame de acesso"
    )


def criar_dado_oficial(modelo, fonte, verificado=True, **campos):
    estado = VerificationStatus.VERIFIED if verificado else VerificationStatus.UNVERIFIED
    return modelo.objects.create(
        origin=Origin.OFFICIAL, source=fonte, verification_status=estado, **campos
    )


def criar_concurso(fonte, verificado=True):
    instituicao = criar_dado_oficial(Institution, fonte, verificado, name="Instituição de Exemplo")
    return criar_dado_oficial(
        AdmissionCycle, fonte, verificado, institution=instituicao, academic_year="2026/2027"
    )


def criar_programa(fonte, concurso, verificado=True, nome="Ciências Exactas"):
    return criar_dado_oficial(Syllabus, fonte, verificado, admission_cycle=concurso, name=nome)


def criar_topico(disciplina, titulo="Funções", **campos):
    return Topic.objects.create(subject=disciplina, title=titulo, **campos)
