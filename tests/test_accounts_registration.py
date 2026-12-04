import os
import subprocess
import sys
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

User = get_user_model()

RAIZ = Path(__file__).resolve().parent.parent
SENHA = "uma-palavra-passe-longa-123"


def dados(**alteracoes):
    base = {
        "username": "ana",
        "email": "ana@exemplo.ao",
        "password1": SENHA,
        "password2": SENHA,
    }
    base.update(alteracoes)
    return base


def valor_da_opcao(modulo, extra=None):
    """Lê REGISTRATION_OPEN num processo à parte, para ver o valor por defeito de cada módulo."""
    env = {k: v for k, v in os.environ.items() if k != "DJANGO_REGISTRATION_OPEN"}
    env.update(extra or {})
    codigo = f"from config.settings import {modulo}; print({modulo}.REGISTRATION_OPEN)"
    resultado = subprocess.run(
        [sys.executable, "-c", codigo], capture_output=True, text=True, cwd=RAIZ, env=env
    )
    assert resultado.returncode == 0, resultado.stderr
    return resultado.stdout.strip()


def test_o_registo_vem_fechado_por_defeito():
    assert valor_da_opcao("base") == "False"


def test_o_registo_abre_se_o_ambiente_pedir():
    assert valor_da_opcao("base", {"DJANGO_REGISTRATION_OPEN": "true"}) == "True"


def test_no_desenvolvimento_o_registo_vem_aberto():
    assert valor_da_opcao("dev") == "True"


@pytest.mark.django_db
def test_com_o_registo_fechado_a_pagina_diz_e_nao_mostra_formulario(client, settings):
    settings.REGISTRATION_OPEN = False

    resposta = client.get(reverse("registo"))

    pagina = resposta.content.decode()
    assert resposta.status_code == 200
    assert "O registo de estudantes ainda não está aberto." in pagina
    assert "<form" not in pagina


@pytest.mark.django_db
def test_com_o_registo_fechado_nao_se_criam_contas(client, settings):
    settings.REGISTRATION_OPEN = False

    resposta = client.post(reverse("registo"), dados())

    assert resposta.status_code == 403
    assert not User.objects.exists()


@pytest.mark.django_db
def test_com_o_registo_aberto_o_formulario_tem_os_campos_certos(client, settings):
    settings.REGISTRATION_OPEN = True

    pagina = client.get(reverse("registo")).content.decode()

    for rotulo in ("Nome de utilizador", "Email", "Palavra-passe", "Confirmar palavra-passe"):
        assert rotulo in pagina
    assert 'autocomplete="username"' in pagina
    assert 'autocomplete="email"' in pagina
    assert pagina.count('autocomplete="new-password"') == 2
    assert "csrfmiddlewaretoken" in pagina


@pytest.mark.django_db
def test_um_registo_valido_cria_a_conta_e_inicia_a_sessao(client, settings):
    settings.REGISTRATION_OPEN = True

    resposta = client.post(reverse("registo"), dados(), follow=True)

    utilizador = User.objects.get(username="ana")
    assert utilizador.email == "ana@exemplo.ao"
    assert utilizador.password != SENHA
    assert utilizador.check_password(SENHA)
    assert client.session["_auth_user_id"] == str(utilizador.pk)
    assert resposta.redirect_chain[-1][0] == reverse("home")
    assert "Conta criada." in resposta.content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("alteracao", "mensagem"),
    [
        ({"email": ""}, "Este campo é obrigatório."),
        ({"password2": "outra-palavra-passe-123"}, "não coincidem"),
        ({"password1": "12345678", "password2": "12345678"}, "inteiramente numérica"),
    ],
)
def test_dados_invalidos_nao_criam_conta_e_explicam_o_erro(client, settings, alteracao, mensagem):
    settings.REGISTRATION_OPEN = True

    resposta = client.post(reverse("registo"), dados(**alteracao))

    pagina = resposta.content.decode()
    assert resposta.status_code == 200
    assert mensagem in pagina
    assert "Erro:" in pagina
    assert not User.objects.exists()


@pytest.mark.django_db
@pytest.mark.parametrize("email_repetido", ["ana@exemplo.ao", "ANA@Exemplo.AO"])
def test_um_email_repetido_e_recusado_no_campo(client, settings, email_repetido):
    settings.REGISTRATION_OPEN = True
    User.objects.create_user("ana", "ana@exemplo.ao", SENHA)

    resposta = client.post(reverse("registo"), dados(username="bia", email=email_repetido))

    assert "Já existe uma conta com este email." in resposta.content.decode()
    assert User.objects.count() == 1


@pytest.mark.django_db
def test_um_nome_de_utilizador_repetido_e_recusado(client, settings):
    settings.REGISTRATION_OPEN = True
    User.objects.create_user("ana", "outra@exemplo.ao", SENHA)

    resposta = client.post(reverse("registo"), dados())

    assert "Erro:" in resposta.content.decode()
    assert User.objects.count() == 1


@pytest.mark.django_db
def test_o_campo_com_erro_fica_marcado_para_leitores_de_ecra(client, settings):
    settings.REGISTRATION_OPEN = True

    pagina = client.post(reverse("registo"), dados(email="")).content.decode()

    assert 'aria-invalid="true"' in pagina


@pytest.mark.django_db
def test_quem_ja_tem_sessao_e_enviado_para_a_pagina_inicial(client, settings):
    settings.REGISTRATION_OPEN = True
    User.objects.create_user("ana", "ana@exemplo.ao", SENHA)
    client.login(username="ana", password=SENHA)

    resposta = client.get(reverse("registo"))

    assert resposta.status_code == 302
    assert resposta.url == reverse("home")


@pytest.mark.django_db
def test_o_registo_exige_o_token_de_seguranca_csrf(settings):
    settings.REGISTRATION_OPEN = True
    cliente = Client(enforce_csrf_checks=True)

    resposta = cliente.post(reverse("registo"), dados())

    assert resposta.status_code == 403
    assert not User.objects.exists()
