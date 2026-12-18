import json
from datetime import date
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Max

from academics.models import (
    AdmissionCycle,
    Institution,
    Origin,
    Source,
    Subject,
    VerificationStatus,
)
from content.models import Syllabus, SyllabusItem, Topic

COMPRIMENTO_MAXIMO = 200
OFICIAL_POR_VERIFICAR = {
    "origin": Origin.OFFICIAL,
    "verification_status": VerificationStatus.UNVERIFIED,
}


def ler_ficheiro(caminho):
    try:
        texto = Path(caminho).read_text(encoding="utf-8")
    except OSError as erro:
        raise CommandError(f"Não consegui ler o ficheiro: {erro}") from erro
    try:
        dados = json.loads(texto)
    except json.JSONDecodeError as erro:
        raise CommandError(f"O ficheiro não é um JSON válido: {erro}") from erro
    validar(dados)
    return dados


def validar(dados):
    for chave in ("source", "institution", "academic_year", "syllabus", "subject", "topics"):
        if chave not in dados:
            raise CommandError(f"Falta a chave «{chave}» no ficheiro.")
    if not dados["topics"]:
        raise CommandError("O ficheiro não tem tópicos.")
    for topico in dados["topics"]:
        validar_texto(topico, "tópico")
        if topico.get("grade") not in (10, 11, 12):
            raise CommandError(
                f"O tópico «{topico.get('label', '')}» precisa de uma classe: 10, 11 ou 12."
            )
        for filho in topico.get("children", []):
            validar_texto(filho, "subtópico")


def validar_texto(item, nome):
    numeracao = str(item.get("label", "")).strip()
    texto = str(item.get("text", "")).strip()
    if not texto:
        raise CommandError(f"Há um {nome} sem texto (numeração «{numeracao}»).")
    if len(texto) > COMPRIMENTO_MAXIMO:
        raise CommandError(
            f"O texto do {nome} «{numeracao}» tem mais de {COMPRIMENTO_MAXIMO} caracteres."
        )


class Command(BaseCommand):
    help = "Importa um programa oficial de um ficheiro JSON, como oficial e por verificar."

    def add_arguments(self, parser):
        parser.add_argument("ficheiro", help="Caminho do ficheiro JSON do programa.")
        parser.add_argument(
            "--dry-run", action="store_true", help="Mostra o que faria, sem gravar nada."
        )

    def handle(self, *args, **opcoes):
        dados = ler_ficheiro(opcoes["ficheiro"])
        with transaction.atomic():
            criados, contagens = self.importar(dados)
            if opcoes["dry_run"]:
                transaction.set_rollback(True)

        for nota in dados.get("notes", []):
            self.stdout.write(f"Nota do ficheiro: {nota}")
        for nome in criados:
            self.stdout.write(f"Criado: {nome}")
        self.stdout.write(
            f"{contagens['topicos']} tópicos de topo, {contagens['subtopicos']} subtópicos "
            f"e {contagens['itens']} itens do programa."
        )
        if opcoes["dry_run"]:
            self.stdout.write(self.style.WARNING("Ensaio: nada foi gravado."))
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    "Importado como oficial e por verificar. Compara com o documento no "
                    "administrador e só depois marca como verificado."
                )
            )

    def importar(self, dados):
        criados = []
        fonte, novo = Source.objects.get_or_create(
            kind=dados["source"]["kind"],
            title=dados["source"]["title"],
            defaults={"url": dados["source"].get("url", ""), "retrieved_on": date.today()},
        )
        if novo:
            criados.append(f"fonte «{fonte}»")
        instituicao = Institution.objects.filter(name=dados["institution"]["name"]).first()
        if instituicao is None:
            instituicao = Institution.objects.create(
                name=dados["institution"]["name"],
                acronym=dados["institution"].get("acronym", ""),
                source=fonte,
                **OFICIAL_POR_VERIFICAR,
            )
            criados.append(f"instituição «{instituicao}»")
        concurso, novo = AdmissionCycle.objects.get_or_create(
            institution=instituicao,
            academic_year=dados["academic_year"],
            defaults={"source": fonte, **OFICIAL_POR_VERIFICAR},
        )
        if novo:
            criados.append(f"concurso de acesso «{concurso}»")
        disciplina, novo = Subject.objects.get_or_create(name=dados["subject"])
        if novo:
            criados.append(f"disciplina «{disciplina}»")
        programa, novo = Syllabus.objects.get_or_create(
            admission_cycle=concurso,
            name=dados["syllabus"],
            defaults={"source": fonte, **OFICIAL_POR_VERIFICAR},
        )
        if novo:
            criados.append(f"programa oficial «{programa}»")
        if programa.items.filter(topic__subject=disciplina).exists():
            raise CommandError(
                f"O programa «{programa}» já tem itens de {disciplina}. Para importar outra vez, "
                "apaga primeiro esses itens e os tópicos no administrador."
            )
        return criados, self.criar_topicos(dados, programa, disciplina)

    def criar_topicos(self, dados, programa, disciplina):
        ultima = programa.items.aggregate(ultima=Max("position"))["ultima"] or 0
        contagens = {"topicos": 0, "subtopicos": 0, "itens": 0}

        def criar_item(topico, dados_do_item):
            nonlocal ultima
            ultima += 1
            SyllabusItem.objects.create(
                syllabus=programa,
                topic=topico,
                official_label=str(dados_do_item.get("label", "")).strip(),
                official_text=dados_do_item["text"].strip(),
                position=ultima,
            )
            contagens["itens"] += 1

        for ordem, dados_do_topico in enumerate(dados["topics"], start=1):
            topico = Topic.objects.create(
                subject=disciplina,
                grade=dados_do_topico["grade"],
                title=dados_do_topico["text"].strip(),
                position=ordem,
            )
            contagens["topicos"] += 1
            criar_item(topico, dados_do_topico)
            for sub_ordem, dados_do_filho in enumerate(dados_do_topico.get("children", []), 1):
                filho = Topic.objects.create(
                    subject=disciplina,
                    parent=topico,
                    title=dados_do_filho["text"].strip(),
                    position=sub_ordem,
                )
                contagens["subtopicos"] += 1
                criar_item(filho, dados_do_filho)
        return contagens
