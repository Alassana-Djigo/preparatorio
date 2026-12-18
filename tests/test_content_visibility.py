import pytest
from content_factories import criar_concurso, criar_fonte, criar_programa, criar_topico

from academics.models import Origin, Subject
from content.models import Syllabus, SyllabusItem, Topic


@pytest.fixture
def matematica(db):
    return Subject.objects.create(name="Matemática")


def ligar(programa, topico, texto="Texto oficial"):
    return SyllabusItem.objects.create(syllabus=programa, topic=topico, official_text=texto)


@pytest.mark.django_db
def test_um_programa_oficial_verificado_e_publico(settings):
    settings.SHOW_DEMO_DATA = False
    fonte = criar_fonte()
    programa = criar_programa(fonte, criar_concurso(fonte))

    assert list(Syllabus.objects.public()) == [programa]
    assert programa.provenance_label == "Oficial verificado"


@pytest.mark.django_db
def test_um_programa_por_verificar_nunca_e_publico(settings):
    fonte = criar_fonte()
    criar_programa(fonte, criar_concurso(fonte), verificado=False)

    for mostrar in (False, True):
        settings.SHOW_DEMO_DATA = mostrar
        assert not Syllabus.objects.public().exists()


@pytest.mark.django_db
def test_um_programa_verificado_num_concurso_por_verificar_nao_e_publico(settings):
    settings.SHOW_DEMO_DATA = True
    fonte = criar_fonte()
    criar_programa(fonte, criar_concurso(fonte, verificado=False))

    assert not Syllabus.objects.public().exists()


@pytest.mark.django_db
def test_a_demonstracao_so_e_publica_com_a_opcao_ligada_e_leva_etiqueta(settings):
    fonte = criar_fonte()
    programa = Syllabus.objects.create(
        admission_cycle=criar_concurso(fonte), name="Programa de exemplo", origin=Origin.DEMO
    )

    settings.SHOW_DEMO_DATA = False
    assert not Syllabus.objects.public().exists()

    settings.SHOW_DEMO_DATA = True
    assert list(Syllabus.objects.public()) == [programa]
    assert programa.provenance_label == "Dados de demonstração"


@pytest.mark.django_db
def test_so_os_topicos_de_programas_publicos_chegam_ao_estudante(matematica, settings):
    settings.SHOW_DEMO_DATA = False
    fonte = criar_fonte()
    concurso = criar_concurso(fonte)
    publico = criar_programa(fonte, concurso, nome="Público")
    por_verificar = criar_programa(fonte, concurso, verificado=False, nome="Por verificar")
    visivel = criar_topico(matematica, "Visível")
    escondido = criar_topico(matematica, "Escondido")
    sem_programa = criar_topico(matematica, "Sem programa")
    ligar(publico, visivel)
    ligar(por_verificar, escondido)

    resultado = list(Topic.objects.public())

    assert resultado == [visivel]
    assert sem_programa not in resultado


@pytest.mark.django_db
def test_um_topico_em_dois_programas_aparece_uma_so_vez(matematica, settings):
    settings.SHOW_DEMO_DATA = False
    fonte = criar_fonte()
    concurso = criar_concurso(fonte)
    um = criar_programa(fonte, concurso, nome="Um")
    outro = criar_programa(fonte, concurso, nome="Outro")
    topico = criar_topico(matematica)
    ligar(um, topico)
    ligar(outro, topico)

    assert list(Topic.objects.public()) == [topico]


@pytest.mark.django_db
def test_os_itens_seguem_a_visibilidade_do_programa(matematica, settings):
    settings.SHOW_DEMO_DATA = False
    fonte = criar_fonte()
    concurso = criar_concurso(fonte)
    publico = criar_programa(fonte, concurso, nome="Público")
    escondido = criar_programa(fonte, concurso, verificado=False, nome="Escondido")
    item_publico = ligar(publico, criar_topico(matematica, "A"))
    ligar(escondido, criar_topico(matematica, "B"))

    assert list(SyllabusItem.objects.public()) == [item_publico]
