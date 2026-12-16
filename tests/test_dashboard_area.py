import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from academics.models import Institution, Origin, Source, VerificationStatus

User = get_user_model()
SENHA = "uma-palavra-passe-longa-123"


@pytest.fixture
def ana(db):
    return User.objects.create_user("ana", "ana@exemplo.ao", SENHA)


@pytest.fixture
def sessao(client, ana):
    client.login(username="ana", password=SENHA)
    return client


@pytest.fixture
def fonte(db):
    return Source.objects.create(kind=Source.Kind.NOTICE, title="Edital de exemplo")


def pagina_da_area(client):
    return client.get(reverse("area")).content.decode()


@pytest.mark.django_db
def test_quem_nao_tem_sessao_e_enviado_para_entrar_e_depois_volta(client, ana):
    resposta = client.get(reverse("area"))

    assert resposta.status_code == 302
    assert resposta.url == f"{reverse('entrar')}?next={reverse('area')}"

    entrada = client.post(resposta.url, {"username": "ana", "password": SENHA})
    assert entrada.status_code == 302
    assert entrada.url == reverse("area")


@pytest.mark.django_db
def test_a_area_cumprimenta_e_diz_o_que_ainda_nao_existe(sessao):
    pagina = pagina_da_area(sessao)

    assert "Olá, ana." in pagina
    assert "Ainda não escolheste a universidade e o curso." in pagina
    assert '<button class="botao" type="button" disabled>Escolher curso</button>' in pagina
    assert pagina.count("<h1") == 1


@pytest.mark.django_db
def test_sem_dados_verificados_a_area_diz_que_nao_ha_universidades(sessao, settings):
    settings.SHOW_DEMO_DATA = False

    pagina = pagina_da_area(sessao)

    assert "Ainda não há universidades verificadas na plataforma." in pagina


@pytest.mark.django_db
def test_em_producao_so_aparece_o_oficial_verificado(sessao, settings, fonte):
    settings.SHOW_DEMO_DATA = False
    Institution.objects.create(
        name="Universidade Verificada",
        acronym="UV",
        origin=Origin.OFFICIAL,
        source=fonte,
        verification_status=VerificationStatus.VERIFIED,
    )
    Institution.objects.create(name="Universidade Por Verificar", origin=Origin.OFFICIAL)
    Institution.objects.create(name="Universidade de Demonstração")

    pagina = pagina_da_area(sessao)

    assert "Universidade Verificada (UV)" in pagina
    assert "Oficial verificado" in pagina
    assert "Universidade Por Verificar" not in pagina
    assert "Universidade de Demonstração" not in pagina
    assert "Ainda não há universidades" not in pagina


@pytest.mark.django_db
def test_com_a_demonstracao_ligada_aparece_com_a_etiqueta_mas_nunca_o_por_verificar(
    sessao, settings
):
    settings.SHOW_DEMO_DATA = True
    Institution.objects.create(name="Universidade de Demonstração")
    Institution.objects.create(name="Universidade Por Verificar", origin=Origin.OFFICIAL)

    pagina = pagina_da_area(sessao)

    assert "Universidade de Demonstração" in pagina
    assert "Dados de demonstração" in pagina
    assert "Universidade Por Verificar" not in pagina


@pytest.mark.django_db
def test_o_logotipo_leva_cada_pessoa_ao_sitio_certo(client, ana):
    anonimo = client.get(reverse("home")).content.decode()
    assert f'class="marca" href="{reverse("home")}"' in anonimo

    client.login(username="ana", password=SENHA)
    com_sessao = client.get(reverse("area")).content.decode()
    assert f'class="marca" href="{reverse("area")}"' in com_sessao
