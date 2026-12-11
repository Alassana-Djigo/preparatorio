import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

User = get_user_model()
SENHA = "uma-palavra-passe-longa-123"
ERRO_DE_ENTRADA = "Nome de utilizador ou palavra-passe incorretos."


@pytest.fixture
def ana(db):
    return User.objects.create_user("ana", "ana@exemplo.ao", SENHA)


def entrar(client, username="ana", password=SENHA, **extra):
    return client.post(reverse("entrar"), {"username": username, "password": password, **extra})


@pytest.mark.django_db
def test_a_pagina_de_entrada_tem_os_campos_certos(client):
    pagina = client.get(reverse("entrar")).content.decode()

    assert "Nome de utilizador" in pagina
    assert "Palavra-passe" in pagina
    assert 'autocomplete="username"' in pagina
    assert 'autocomplete="current-password"' in pagina
    assert "csrfmiddlewaretoken" in pagina
    assert pagina.count("<h1") == 1


@pytest.mark.django_db
@pytest.mark.parametrize("aberto", [False, True])
def test_a_ligacao_para_criar_conta_so_aparece_com_o_registo_aberto(client, settings, aberto):
    settings.REGISTRATION_OPEN = aberto

    pagina = client.get(reverse("entrar")).content.decode()

    assert ("Ainda não tens conta?" in pagina) is aberto


@pytest.mark.django_db
def test_uma_entrada_valida_inicia_a_sessao_e_cumprimenta(client, ana):
    resposta = client.post(reverse("entrar"), {"username": "ana", "password": SENHA}, follow=True)

    assert client.session["_auth_user_id"] == str(ana.pk)
    assert resposta.redirect_chain[-1][0] == reverse("home")
    assert "Bem-vindo de volta, ana." in resposta.content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("username", "password"),
    [("ana", "palavra-passe-errada-123"), ("ninguem", SENHA)],
)
def test_dados_errados_dao_sempre_a_mesma_mensagem(client, ana, username, password):
    resposta = entrar(client, username, password)

    assert resposta.status_code == 200
    assert ERRO_DE_ENTRADA in resposta.content.decode()
    assert "_auth_user_id" not in client.session


@pytest.mark.django_db
def test_uma_conta_inativa_nao_entra(client, ana):
    ana.is_active = False
    ana.save()

    resposta = entrar(client)

    assert ERRO_DE_ENTRADA in resposta.content.decode()
    assert "_auth_user_id" not in client.session


@pytest.mark.django_db
def test_um_destino_interno_e_respeitado(client, ana):
    resposta = entrar(client, next=reverse("registo"))

    assert resposta.status_code == 302
    assert resposta.url == reverse("registo")


@pytest.mark.django_db
def test_um_destino_externo_e_ignorado(client, ana):
    resposta = entrar(client, next="https://exemplo.com/roubo")

    assert resposta.status_code == 302
    assert resposta.url == reverse("home")


@pytest.mark.django_db
def test_quem_ja_tem_sessao_e_enviado_para_a_pagina_inicial(client, ana):
    client.login(username="ana", password=SENHA)

    resposta = client.get(reverse("entrar"))

    assert resposta.status_code == 302
    assert resposta.url == reverse("home")


@pytest.mark.django_db
def test_a_entrada_exige_o_token_de_seguranca_csrf(ana):
    cliente = Client(enforce_csrf_checks=True)

    resposta = cliente.post(reverse("entrar"), {"username": "ana", "password": SENHA})

    assert resposta.status_code == 403
    assert "_auth_user_id" not in cliente.session


@pytest.mark.django_db
def test_sair_nao_funciona_com_um_simples_pedido_get(client, ana):
    client.login(username="ana", password=SENHA)

    resposta = client.get(reverse("sair"))

    assert resposta.status_code == 405
    assert client.session["_auth_user_id"] == str(ana.pk)


@pytest.mark.django_db
def test_sair_termina_a_sessao_e_confirma(client, ana):
    client.login(username="ana", password=SENHA)

    resposta = client.post(reverse("sair"), follow=True)

    assert "_auth_user_id" not in client.session
    assert resposta.redirect_chain[-1][0] == reverse("home")
    assert "Sessão terminada." in resposta.content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize("aberto", [False, True])
def test_o_cabecalho_de_quem_nao_tem_sessao(client, settings, aberto):
    settings.REGISTRATION_OPEN = aberto

    pagina = client.get(reverse("home")).content.decode()

    assert f'href="{reverse("entrar")}"' in pagina
    assert "Sair" not in pagina
    assert (f'class="botao" href="{reverse("registo")}"' in pagina) is aberto


@pytest.mark.django_db
def test_o_cabecalho_de_quem_tem_sessao_mostra_sair_como_formulario(client, ana):
    client.login(username="ana", password=SENHA)

    pagina = client.get(reverse("home")).content.decode()

    assert f'action="{reverse("sair")}"' in pagina
    assert 'method="post"' in pagina
    assert "Sair" in pagina
    assert f'href="{reverse("entrar")}"' not in pagina


def test_as_definicoes_de_entrada_e_saida(settings):
    assert settings.LOGIN_URL == "entrar"
    assert settings.LOGIN_REDIRECT_URL == "home"
    assert settings.LOGOUT_REDIRECT_URL == "home"
