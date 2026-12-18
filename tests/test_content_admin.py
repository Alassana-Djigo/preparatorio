import pytest
from content_factories import criar_concurso, criar_fonte, criar_topico
from django.contrib import admin
from django.urls import reverse

from academics.models import Origin, Subject, VerificationStatus
from content.models import Syllabus, SyllabusItem, Topic


@pytest.mark.parametrize("modelo", [Syllabus, Topic])
def test_os_modelos_do_conteudo_podem_ser_geridos_no_admin(modelo):
    assert admin.site.is_registered(modelo)


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("modelo", "rotulo"),
    [("topic", "Tópico superior"), ("topic", "Classe"), ("syllabus", "Concurso de acesso")],
)
def test_o_admin_do_conteudo_mostra_os_rotulos_em_portugues(admin_client, modelo, rotulo):
    resposta = admin_client.get(reverse(f"admin:content_{modelo}_add"))

    assert rotulo in resposta.content.decode()


@pytest.mark.django_db
def test_o_admin_cria_um_programa_com_os_seus_itens(admin_client):
    fonte = criar_fonte()
    concurso = criar_concurso(fonte)
    topico = criar_topico(Subject.objects.create(name="Matemática"), "Funções", grade=10)

    resposta = admin_client.post(
        reverse("admin:content_syllabus_add"),
        {
            "admission_cycle": concurso.pk,
            "name": "Ciências Exactas",
            "origin": Origin.OFFICIAL,
            "source": fonte.pk,
            "verification_status": VerificationStatus.UNVERIFIED,
            "items-TOTAL_FORMS": 1,
            "items-INITIAL_FORMS": 0,
            "items-MIN_NUM_FORMS": 0,
            "items-MAX_NUM_FORMS": 1000,
            "items-0-position": 1,
            "items-0-official_label": "1",
            "items-0-official_text": "Funções",
            "items-0-topic": topico.pk,
        },
    )

    assert resposta.status_code == 302
    item = SyllabusItem.objects.get()
    assert item.syllabus.name == "Ciências Exactas"
    assert item.official_label == "1"


@pytest.mark.django_db
def test_a_acao_verifica_um_programa_oficial_com_fonte(admin_client):
    fonte = criar_fonte()
    programa = Syllabus.objects.create(
        admission_cycle=criar_concurso(fonte),
        name="Ciências Exactas",
        origin=Origin.OFFICIAL,
        source=fonte,
    )

    admin_client.post(
        reverse("admin:content_syllabus_changelist"),
        {"action": "mark_verified", "_selected_action": [programa.pk]},
    )

    programa.refresh_from_db()
    assert programa.verification_status == VerificationStatus.VERIFIED
    assert programa.verified_on is not None


@pytest.mark.django_db
def test_o_admin_recusa_um_subtopico_de_outra_disciplina(admin_client):
    matematica = Subject.objects.create(name="Matemática")
    fisica = Subject.objects.create(name="Física")
    topo = criar_topico(matematica, "Funções", grade=10)

    resposta = admin_client.post(
        reverse("admin:content_topic_add"),
        {"subject": fisica.pk, "parent": topo.pk, "title": "Cinemática", "position": 1},
    )

    assert resposta.status_code == 200
    assert "O tópico superior tem de ser da mesma disciplina." in resposta.content.decode()
    assert Topic.objects.count() == 1


@pytest.mark.django_db
def test_o_admin_recusa_a_classe_num_subtopico(admin_client):
    matematica = Subject.objects.create(name="Matemática")
    topo = criar_topico(matematica, "Funções", grade=10)

    resposta = admin_client.post(
        reverse("admin:content_topic_add"),
        {
            "subject": matematica.pk,
            "parent": topo.pk,
            "grade": 10,
            "title": "Função linear",
            "position": 1,
        },
    )

    assert resposta.status_code == 200
    assert "Só os tópicos de topo têm classe." in resposta.content.decode()
    assert Topic.objects.count() == 1
