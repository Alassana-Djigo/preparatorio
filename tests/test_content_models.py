import pytest
from content_factories import criar_concurso, criar_fonte, criar_programa, criar_topico
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from academics.models import Origin, Subject, VerificationStatus
from content.models import Syllabus, SyllabusItem, Topic


@pytest.fixture
def matematica(db):
    return Subject.objects.create(name="Matemática")


@pytest.fixture
def fisica(db):
    return Subject.objects.create(name="Física")


@pytest.mark.django_db
def test_um_subtopico_tem_de_ser_da_mesma_disciplina(matematica, fisica):
    topo = criar_topico(matematica, "Funções", grade=10)

    with pytest.raises(ValidationError) as erro:
        criar_topico(fisica, "Cinemática", parent=topo)

    assert "O tópico superior tem de ser da mesma disciplina." in str(erro.value)


@pytest.mark.django_db
def test_um_topico_nao_fica_dentro_de_si_proprio(matematica):
    topico = criar_topico(matematica)
    topico.parent = topico

    with pytest.raises(ValidationError) as erro:
        topico.save()

    assert "Um tópico não pode ficar dentro dele próprio." in str(erro.value)


@pytest.mark.django_db
def test_nao_ha_ciclos_na_arvore(matematica):
    a = criar_topico(matematica, "A")
    b = criar_topico(matematica, "B", parent=a)
    a.parent = b

    with pytest.raises(ValidationError):
        a.save()


@pytest.mark.django_db
def test_so_os_topicos_de_topo_tem_classe(matematica):
    topo = criar_topico(matematica, "Funções", grade=10)

    with pytest.raises(IntegrityError), transaction.atomic():
        criar_topico(matematica, "Função linear", parent=topo, grade=10)


@pytest.mark.django_db
def test_a_classe_num_subtopico_mostra_uma_mensagem_clara(matematica):
    topo = criar_topico(matematica, "Funções", grade=10)
    subtopico = Topic(subject=matematica, parent=topo, title="Função linear", grade=10)

    with pytest.raises(ValidationError) as erro:
        subtopico.full_clean()

    assert "Só os tópicos de topo têm classe." in str(erro.value)


@pytest.mark.django_db
@pytest.mark.parametrize("classe", [10, 11, 12])
def test_as_classes_validas(matematica, classe):
    Topic(subject=matematica, title="Tópico", grade=classe).full_clean()


@pytest.mark.django_db
def test_so_se_aceitam_as_classes_10_11_e_12(matematica):
    with pytest.raises(ValidationError) as erro:
        Topic(subject=matematica, title="Tópico", grade=9).full_clean()

    assert "grade" in erro.value.message_dict


@pytest.mark.django_db
def test_os_topicos_ficam_pela_ordem_indicada(matematica):
    criar_topico(matematica, "Segundo", position=2)
    criar_topico(matematica, "Primeiro", position=1)

    assert [t.title for t in Topic.objects.all()] == ["Primeiro", "Segundo"]


@pytest.mark.django_db
def test_o_item_guarda_o_texto_oficial_separado_do_titulo(matematica):
    fonte = criar_fonte()
    programa = criar_programa(fonte, criar_concurso(fonte))
    topico = criar_topico(matematica, "Funções reais")

    item = SyllabusItem.objects.create(
        syllabus=programa, topic=topico, official_label="3.5", official_text="Funcoes reais de var."
    )

    assert item.topic.title == "Funções reais"
    assert str(item) == "3.5 Funcoes reais de var."


@pytest.mark.django_db
def test_um_topico_so_aparece_uma_vez_em_cada_programa(matematica):
    fonte = criar_fonte()
    programa = criar_programa(fonte, criar_concurso(fonte))
    topico = criar_topico(matematica)
    SyllabusItem.objects.create(syllabus=programa, topic=topico, official_text="Funções")

    with pytest.raises(IntegrityError), transaction.atomic():
        SyllabusItem.objects.create(syllabus=programa, topic=topico, official_text="Funções")


@pytest.mark.django_db
def test_o_nome_do_programa_nao_se_repete_no_mesmo_concurso():
    fonte = criar_fonte()
    concurso = criar_concurso(fonte)
    criar_programa(fonte, concurso, nome="Ciências Exactas")

    with pytest.raises(IntegrityError), transaction.atomic():
        criar_programa(fonte, concurso, nome="Ciências Exactas")


@pytest.mark.django_db
def test_um_programa_verificado_sem_fonte_oficial_mostra_uma_mensagem_clara():
    fonte = criar_fonte()
    programa = Syllabus(
        admission_cycle=criar_concurso(fonte),
        name="Ciências Exactas",
        origin=Origin.OFFICIAL,
        verification_status=VerificationStatus.VERIFIED,
    )

    with pytest.raises(ValidationError) as erro:
        programa.full_clean()

    assert "Um dado verificado tem de ser oficial e ter fonte." in str(erro.value)


@pytest.mark.django_db
def test_apagar_um_programa_apaga_os_itens_mas_nao_os_topicos(matematica):
    fonte = criar_fonte()
    programa = criar_programa(fonte, criar_concurso(fonte))
    topico = criar_topico(matematica)
    SyllabusItem.objects.create(syllabus=programa, topic=topico, official_text="Funções")

    programa.delete()

    assert not SyllabusItem.objects.exists()
    assert Topic.objects.filter(pk=topico.pk).exists()


@pytest.mark.django_db
def test_um_topico_pedido_por_um_programa_nao_se_apaga(matematica):
    fonte = criar_fonte()
    programa = criar_programa(fonte, criar_concurso(fonte))
    topico = criar_topico(matematica)
    SyllabusItem.objects.create(syllabus=programa, topic=topico, official_text="Funções")

    with pytest.raises(ProtectedError):
        topico.delete()
