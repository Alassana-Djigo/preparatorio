import json
from collections import Counter
from io import StringIO
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command

from academics.models import (
    AdmissionCycle,
    Institution,
    Origin,
    Source,
    Subject,
    VerificationStatus,
)
from content.models import Syllabus, SyllabusItem, Topic

DADOS_DA_UAN = (
    Path(__file__).resolve().parent.parent
    / "content"
    / "data"
    / "uan-2026-2027-ciencias-exactas-matematica.json"
)


def programa_pequeno(**alteracoes):
    dados = {
        "source": {
            "kind": "official_program",
            "title": "Tópicos de exemplo",
            "url": "https://exemplo.ao/topicos.pdf",
        },
        "institution": {"name": "Universidade de Exemplo", "acronym": "UE"},
        "academic_year": "2026/2027",
        "syllabus": "Ciências Exactas",
        "subject": "Matemática",
        "notes": ["Uma nota do ficheiro."],
        "topics": [
            {
                "label": "1",
                "text": "Funções.",
                "grade": 10,
                "children": [
                    {"label": "1.1", "text": "Função linear."},
                    {"label": "3.5", "text": "Numeração tal como no documento."},
                ],
            },
            {"label": "2", "text": "Trigonometria.", "grade": 11, "children": []},
        ],
    }
    dados.update(alteracoes)
    return dados


def escrever(tmp_path, dados, nome="programa.json"):
    caminho = tmp_path / nome
    caminho.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    return str(caminho)


def importar(caminho, *argumentos):
    saida = StringIO()
    call_command("import_syllabus", caminho, *argumentos, stdout=saida)
    return saida.getvalue()


@pytest.mark.django_db
def test_importa_a_estrutura_do_programa(tmp_path):
    importar(escrever(tmp_path, programa_pequeno()))

    programa = Syllabus.objects.get()
    assert programa.name == "Ciências Exactas"
    assert str(programa.admission_cycle) == "Universidade de Exemplo 2026/2027"
    assert Topic.objects.count() == 4
    funcoes = Topic.objects.get(title="Funções.")
    assert funcoes.grade == 10
    assert funcoes.parent is None
    assert list(funcoes.children.values_list("title", flat=True)) == [
        "Função linear.",
        "Numeração tal como no documento.",
    ]
    assert Topic.objects.get(title="Função linear.").grade is None
    assert programa.items.count() == 4
    assert (
        programa.items.get(official_text="Numeração tal como no documento.").official_label == "3.5"
    )
    assert Subject.objects.get().name == "Matemática"


@pytest.mark.django_db
def test_tudo_entra_como_oficial_e_por_verificar(tmp_path):
    importar(escrever(tmp_path, programa_pequeno()))

    fonte = Source.objects.get()
    assert fonte.kind == Source.Kind.OFFICIAL_PROGRAM
    assert fonte.url == "https://exemplo.ao/topicos.pdf"
    for modelo in (Institution, AdmissionCycle, Syllabus):
        objeto = modelo.objects.get()
        assert objeto.origin == Origin.OFFICIAL
        assert objeto.source == fonte
        assert objeto.verification_status == VerificationStatus.UNVERIFIED


@pytest.mark.django_db
@pytest.mark.parametrize("mostrar_demonstracao", [False, True])
def test_antes_de_verificar_nada_chega_ao_estudante(tmp_path, settings, mostrar_demonstracao):
    settings.SHOW_DEMO_DATA = mostrar_demonstracao
    importar(escrever(tmp_path, programa_pequeno()))

    assert not Topic.objects.public().exists()


@pytest.mark.django_db
def test_depois_de_verificar_os_topicos_ficam_publicos(tmp_path, settings):
    settings.SHOW_DEMO_DATA = False
    importar(escrever(tmp_path, programa_pequeno()))

    for modelo in (Institution, AdmissionCycle, Syllabus):
        modelo.objects.update(verification_status=VerificationStatus.VERIFIED)

    assert Topic.objects.public().count() == 4


@pytest.mark.django_db
def test_nao_importa_duas_vezes_a_mesma_disciplina(tmp_path):
    caminho = escrever(tmp_path, programa_pequeno())
    importar(caminho)

    with pytest.raises(CommandError) as erro:
        importar(caminho)

    assert "já tem itens de Matemática" in str(erro.value)
    assert Topic.objects.count() == 4
    assert SyllabusItem.objects.count() == 4


@pytest.mark.django_db
def test_o_ensaio_nao_grava_nada(tmp_path):
    saida = importar(escrever(tmp_path, programa_pequeno()), "--dry-run")

    assert "Ensaio: nada foi gravado." in saida
    for modelo in (Source, Institution, AdmissionCycle, Syllabus, Topic, SyllabusItem, Subject):
        assert not modelo.objects.exists()


@pytest.mark.django_db
def test_reutiliza_o_que_ja_existe(tmp_path):
    instituicao = Institution.objects.create(name="Universidade de Exemplo")
    Subject.objects.create(name="Matemática")

    saida = importar(escrever(tmp_path, programa_pequeno()))

    assert Institution.objects.get() == instituicao
    assert Subject.objects.count() == 1
    assert "Criado: instituição" not in saida
    assert "Criado: programa oficial" in saida


@pytest.mark.django_db
def test_outra_disciplina_entra_no_mesmo_programa(tmp_path):
    importar(escrever(tmp_path, programa_pequeno()))
    fisica = programa_pequeno(
        subject="Física",
        topics=[{"label": "1", "text": "Trabalho e energia.", "grade": 10}],
    )

    importar(escrever(tmp_path, fisica, "fisica.json"))

    assert Syllabus.objects.count() == 1
    assert Syllabus.objects.get().items.count() == 5
    positions = list(SyllabusItem.objects.values_list("position", flat=True))
    assert positions == sorted(positions)
    assert len(set(positions)) == 5


@pytest.mark.django_db
def test_mostra_as_notas_e_o_que_foi_criado(tmp_path):
    saida = importar(escrever(tmp_path, programa_pequeno()))

    assert "Nota do ficheiro: Uma nota do ficheiro." in saida
    assert "Criado: instituição «Universidade de Exemplo»" in saida
    assert "2 tópicos de topo, 2 subtópicos e 4 itens do programa." in saida
    assert "só depois marca como verificado" in saida


def sem_chave(chave):
    dados = programa_pequeno()
    del dados[chave]
    return dados


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("dados", "mensagem"),
    [
        (sem_chave("subject"), "Falta a chave «subject»"),
        (programa_pequeno(topics=[]), "não tem tópicos"),
        (
            programa_pequeno(topics=[{"label": "1", "text": "Funções.", "grade": 9}]),
            "precisa de uma classe",
        ),
        (
            programa_pequeno(topics=[{"label": "1", "text": "  ", "grade": 10}]),
            "sem texto",
        ),
        (
            programa_pequeno(topics=[{"label": "1", "text": "x" * 201, "grade": 10}]),
            "mais de 200 caracteres",
        ),
    ],
)
def test_recusa_ficheiros_com_problemas_sem_gravar_nada(tmp_path, dados, mensagem):
    with pytest.raises(CommandError) as erro:
        importar(escrever(tmp_path, dados))

    assert mensagem in str(erro.value)
    assert not Topic.objects.exists()
    assert not Institution.objects.exists()


@pytest.mark.django_db
def test_recusa_um_ficheiro_que_nao_e_json(tmp_path):
    caminho = tmp_path / "estragado.json"
    caminho.write_text("{isto não é json", encoding="utf-8")

    with pytest.raises(CommandError) as erro:
        importar(str(caminho))

    assert "não é um JSON válido" in str(erro.value)


@pytest.mark.django_db
def test_recusa_um_ficheiro_que_nao_existe(tmp_path):
    with pytest.raises(CommandError) as erro:
        importar(str(tmp_path / "nao-existe.json"))

    assert "Não consegui ler o ficheiro" in str(erro.value)


@pytest.mark.django_db
def test_o_ficheiro_da_uan_tem_os_20_topicos_de_matematica():
    importar(str(DADOS_DA_UAN))

    topos = Topic.objects.filter(parent__isnull=True)
    assert topos.count() == 20
    assert Counter(topos.values_list("grade", flat=True)) == {10: 9, 11: 5, 12: 6}
    assert Topic.objects.filter(parent__isnull=False).count() == 88
    assert SyllabusItem.objects.count() == 108
    assert Subject.objects.get().name == "Matemática"
    numeracao_dos_topos = list(
        SyllabusItem.objects.filter(topic__parent__isnull=True).values_list(
            "official_label", flat=True
        )
    )
    assert numeracao_dos_topos == [str(n) for n in range(1, 21)]


@pytest.mark.django_db
def test_a_numeracao_do_ficheiro_da_uan_so_foge_a_regra_na_gralha_conhecida():
    importar(str(DADOS_DA_UAN))

    fora_da_regra = [
        (item.topic.parent.syllabus_items.get().official_label, item.official_label)
        for item in SyllabusItem.objects.filter(topic__parent__isnull=False)
        if not item.official_label.startswith(
            item.topic.parent.syllabus_items.get().official_label + "."
        )
    ]

    assert fora_da_regra == [("4", "3.5")]


@pytest.mark.django_db
def test_os_textos_do_ficheiro_da_uan_nao_tem_espacos_a_mais():
    importar(str(DADOS_DA_UAN))

    for item in SyllabusItem.objects.all():
        assert item.official_text == item.official_text.strip()
        assert item.official_text
        assert item.topic.title == item.official_text
