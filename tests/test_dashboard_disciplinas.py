import pytest
from content_factories import criar_concurso, criar_fonte, criar_programa, criar_topico
from django.contrib.auth import get_user_model
from django.urls import reverse

from academics.models import Origin, Subject
from content.models import Syllabus, SyllabusItem

User = get_user_model()
SENHA = "uma-palavra-passe-longa-123"


@pytest.fixture
def sessao(client, db):
    User.objects.create_user("ana", "ana@exemplo.ao", SENHA)
    client.login(username="ana", password=SENHA)
    return client


@pytest.fixture
def matematica(db):
    return Subject.objects.create(name="Matemática")


def pagina(client, disciplina):
    return client.get(reverse("disciplina", args=[disciplina.pk])).content.decode()


def ligar(programa, topico, etiqueta="", texto="Texto oficial"):
    return SyllabusItem.objects.create(
        syllabus=programa, topic=topico, official_label=etiqueta, official_text=texto
    )


def programa_publico(settings, verificado=True):
    settings.SHOW_DEMO_DATA = False
    fonte = criar_fonte()
    return criar_programa(fonte, criar_concurso(fonte, verificado), verificado)


@pytest.mark.django_db
def test_quem_nao_tem_sessao_e_enviado_para_entrar(client, matematica, settings):
    programa = programa_publico(settings)
    ligar(programa, criar_topico(matematica, "Funções", grade=10))
    endereco = reverse("disciplina", args=[matematica.pk])

    resposta = client.get(endereco)

    assert resposta.status_code == 302
    assert resposta.url == f"{reverse('entrar')}?next={endereco}"


@pytest.mark.django_db
def test_uma_disciplina_que_nao_existe_da_404(sessao):
    assert sessao.get(reverse("disciplina", args=[9999])).status_code == 404


@pytest.mark.django_db
def test_uma_disciplina_so_com_programas_por_verificar_da_404(sessao, matematica, settings):
    programa = programa_publico(settings, verificado=False)
    ligar(programa, criar_topico(matematica, "Funções", grade=10))

    resposta = sessao.get(reverse("disciplina", args=[matematica.pk]))

    assert resposta.status_code == 404


@pytest.mark.django_db
def test_mostra_as_classes_pela_ordem_com_topicos_e_subtopicos(sessao, matematica, settings):
    programa = programa_publico(settings)
    funcoes = criar_topico(matematica, "Funções", grade=10, position=1)
    trigonometria = criar_topico(matematica, "Trigonometria", grade=11, position=2)
    derivadas = criar_topico(matematica, "Derivadas", grade=12, position=3)
    linear = criar_topico(matematica, "Função linear", parent=funcoes, position=1)
    quadratica = criar_topico(matematica, "Função quadrática", parent=funcoes, position=2)
    for topico in (funcoes, trigonometria, derivadas, linear, quadratica):
        ligar(programa, topico)

    html = pagina(sessao, matematica)

    assert html.index("10.ª classe") < html.index("11.ª classe") < html.index("12.ª classe")
    assert html.count("<details>") == 3
    assert html.count("<h1") == 1
    for numero, titulo in [
        ("1", "Funções"),
        ("1.1", "Função linear"),
        ("1.2", "Função quadrática"),
        ("2", "Trigonometria"),
        ("3", "Derivadas"),
    ]:
        assert f'<span class="numero">{numero}</span>{titulo}' in html


@pytest.mark.django_db
def test_a_numeracao_mostrada_vem_da_ordem_e_nao_da_gralha_do_documento(
    sessao, matematica, settings
):
    programa = programa_publico(settings)
    quarto = criar_topico(matematica, "Distância entre dois pontos", grade=10, position=1)
    ligar(programa, quarto, "4")
    for ordem, (etiqueta, titulo) in enumerate(
        [
            ("4.1", "Plano"),
            ("4.2", "Mediatriz"),
            ("4.3", "Circunferência"),
            ("4.4", "Elipse"),
            ("3.5", "Distância no espaço"),
        ],
        start=1,
    ):
        filho = criar_topico(matematica, titulo, parent=quarto, position=ordem)
        ligar(programa, filho, etiqueta, titulo)

    html = pagina(sessao, matematica)

    assert '<span class="numero">1.5</span>Distância no espaço' in html
    assert "3.5" not in html


@pytest.mark.django_db
def test_so_aparecem_os_topicos_de_programas_publicos(sessao, matematica, settings):
    settings.SHOW_DEMO_DATA = False
    fonte = criar_fonte()
    concurso = criar_concurso(fonte)
    publico = criar_programa(fonte, concurso, nome="Público")
    escondido = criar_programa(fonte, concurso, verificado=False, nome="Escondido")
    ligar(publico, criar_topico(matematica, "Visível", grade=10, position=1))
    ligar(escondido, criar_topico(matematica, "Escondido", grade=10, position=2))

    html = pagina(sessao, matematica)

    assert "Visível" in html
    assert "Escondido" not in html


@pytest.mark.django_db
def test_mostra_o_programa_oficial_e_a_ligacao_ao_documento(sessao, matematica, settings):
    settings.SHOW_DEMO_DATA = False
    fonte = criar_fonte()
    fonte.url = "https://exemplo.ao/topicos.pdf"
    fonte.save()
    programa = criar_programa(fonte, criar_concurso(fonte))
    ligar(programa, criar_topico(matematica, "Funções", grade=10))

    html = pagina(sessao, matematica)

    assert "Programa oficial: Ciências Exactas, Instituição de Exemplo 2026/2027." in html
    assert "Oficial verificado" in html
    assert 'href="https://exemplo.ao/topicos.pdf"' in html
    assert 'rel="noopener"' in html


@pytest.mark.django_db
def test_com_a_demonstracao_ligada_o_programa_leva_a_etiqueta(sessao, matematica, settings):
    settings.SHOW_DEMO_DATA = True
    fonte = criar_fonte()
    programa = Syllabus.objects.create(
        admission_cycle=criar_concurso(fonte), name="Programa de exemplo", origin=Origin.DEMO
    )
    ligar(programa, criar_topico(matematica, "Funções", grade=10))

    html = pagina(sessao, matematica)

    assert "Dados de demonstração" in html
    assert "Funções" in html


@pytest.mark.django_db
def test_um_topico_sem_classe_vai_para_outros_topicos(sessao, matematica, settings):
    programa = programa_publico(settings)
    ligar(programa, criar_topico(matematica, "Sem classe"))

    assert "Outros tópicos" in pagina(sessao, matematica)


@pytest.mark.django_db
def test_a_pagina_nao_faz_uma_consulta_por_topico(
    sessao, matematica, settings, django_assert_max_num_queries
):
    programa = programa_publico(settings)
    for ordem in range(1, 21):
        topo = criar_topico(matematica, f"Tópico {ordem}", grade=10, position=ordem)
        ligar(programa, topo)
        for sub in range(1, 4):
            ligar(
                programa, criar_topico(matematica, f"Sub {ordem}.{sub}", parent=topo, position=sub)
            )

    with django_assert_max_num_queries(8):
        resposta = sessao.get(reverse("disciplina", args=[matematica.pk]))

    assert resposta.status_code == 200


@pytest.mark.django_db
def test_a_area_lista_as_disciplinas_com_programa_publico(sessao, matematica, settings):
    programa = programa_publico(settings)
    ligar(programa, criar_topico(matematica, "Funções", grade=10))
    Subject.objects.create(name="Física")

    html = sessao.get(reverse("area")).content.decode()

    assert f'<a href="{reverse("disciplina", args=[matematica.pk])}">Matemática</a>' in html
    assert "Física" not in html


@pytest.mark.django_db
def test_a_area_diz_quando_ainda_nao_ha_disciplinas(sessao, settings):
    settings.SHOW_DEMO_DATA = False

    html = sessao.get(reverse("area")).content.decode()

    assert "Ainda não há disciplinas disponíveis." in html
