import os
import re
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
NOVA = "outra-palavra-passe-muito-longa-456"


@pytest.fixture(autouse=True)
def recuperacao_ativa(settings):
    settings.PASSWORD_RESET_ENABLED = True


@pytest.fixture
def ana(db):
    return User.objects.create_user("ana", "ana@exemplo.ao", SENHA)


def pedir(client, email="ana@exemplo.ao"):
    return client.post(reverse("recuperar"), {"email": email})


def ligacao_do_email(email):
    return re.search(r"http://testserver(\S+)", email.body).group(1)


def valor_da_opcao(modulo, extra=None):
    """Lê PASSWORD_RESET_ENABLED num processo à parte, para ver o valor por defeito."""
    env = {k: v for k, v in os.environ.items() if k != "DJANGO_PASSWORD_RESET_ENABLED"}
    env.update(extra or {})
    codigo = f"from config.settings import {modulo}; print({modulo}.PASSWORD_RESET_ENABLED)"
    resultado = subprocess.run(
        [sys.executable, "-c", codigo], capture_output=True, text=True, cwd=RAIZ, env=env
    )
    assert resultado.returncode == 0, resultado.stderr
    return resultado.stdout.strip()


def test_a_recuperacao_vem_desligada_por_defeito():
    assert valor_da_opcao("base") == "False"


def test_a_recuperacao_liga_se_o_ambiente_pedir():
    assert valor_da_opcao("base", {"DJANGO_PASSWORD_RESET_ENABLED": "true"}) == "True"


def test_no_desenvolvimento_a_recuperacao_vem_ligada():
    assert valor_da_opcao("dev") == "True"


def test_a_ligacao_do_email_vale_uma_hora(settings):
    assert settings.PASSWORD_RESET_TIMEOUT == 3600


@pytest.mark.django_db
def test_desligada_a_pagina_diz_e_nao_envia_emails(client, ana, settings, mailoutbox):
    settings.PASSWORD_RESET_ENABLED = False

    pagina = client.get(reverse("recuperar"))
    envio = pedir(client)

    assert pagina.status_code == 200
    assert "ainda não está disponível" in pagina.content.decode()
    assert "<form" not in pagina.content.decode()
    assert envio.status_code == 403
    assert mailoutbox == []


@pytest.mark.django_db
@pytest.mark.parametrize("ativa", [False, True])
def test_a_pagina_de_entrada_so_oferece_a_recuperacao_se_estiver_ativa(client, settings, ativa):
    settings.PASSWORD_RESET_ENABLED = ativa

    pagina = client.get(reverse("entrar")).content.decode()

    assert ("Esqueci a palavra-passe" in pagina) is ativa


@pytest.mark.django_db
def test_o_formulario_de_pedido_tem_o_campo_certo(client):
    pagina = client.get(reverse("recuperar")).content.decode()

    assert "Email" in pagina
    assert 'autocomplete="email"' in pagina
    assert "csrfmiddlewaretoken" in pagina
    assert pagina.count("<h1") == 1


@pytest.mark.django_db
def test_um_pedido_valido_envia_um_email_com_a_ligacao(client, ana, mailoutbox):
    resposta = pedir(client)

    assert resposta.status_code == 302
    assert resposta.url == reverse("recuperar_enviado")
    assert len(mailoutbox) == 1
    email = mailoutbox[0]
    assert email.to == ["ana@exemplo.ao"]
    assert email.subject == "Recuperar a palavra-passe do Preparatório"
    assert "Olá, ana." in email.body
    assert "uma hora" in email.body
    assert ligacao_do_email(email).startswith("/conta/recuperar/")


@pytest.mark.django_db
def test_um_email_que_nao_existe_recebe_a_mesma_resposta_e_nenhum_email(client, ana, mailoutbox):
    resposta = pedir(client, "ninguem@exemplo.ao")

    assert resposta.status_code == 302
    assert resposta.url == reverse("recuperar_enviado")
    assert mailoutbox == []


@pytest.mark.django_db
def test_o_email_nao_distingue_maiusculas(client, ana, mailoutbox):
    pedir(client, "ANA@Exemplo.AO")

    assert len(mailoutbox) == 1


@pytest.mark.django_db
def test_uma_conta_inativa_nao_recebe_email(client, ana, mailoutbox):
    ana.is_active = False
    ana.save()

    pedir(client)

    assert mailoutbox == []


@pytest.mark.django_db
def test_o_pedido_exige_o_token_de_seguranca_csrf(ana, mailoutbox):
    cliente = Client(enforce_csrf_checks=True)

    resposta = cliente.post(reverse("recuperar"), {"email": "ana@exemplo.ao"})

    assert resposta.status_code == 403
    assert mailoutbox == []


@pytest.mark.django_db
def test_o_percurso_completo_muda_a_palavra_passe(client, ana, mailoutbox):
    pedir(client)
    ligacao = ligacao_do_email(mailoutbox[0])

    formulario = client.get(ligacao, follow=True)
    destino = formulario.redirect_chain[-1][0]
    assert "Nova palavra-passe" in formulario.content.decode()

    resposta = client.post(destino, {"new_password1": NOVA, "new_password2": NOVA}, follow=True)

    assert resposta.redirect_chain[-1][0] == reverse("recuperar_concluido")
    assert "Palavra-passe alterada" in resposta.content.decode()
    ana.refresh_from_db()
    assert ana.check_password(NOVA)
    assert not ana.check_password(SENHA)
    assert client.login(username="ana", password=NOVA)


@pytest.mark.django_db
def test_a_ligacao_so_funciona_uma_vez(client, ana, mailoutbox):
    pedir(client)
    ligacao = ligacao_do_email(mailoutbox[0])
    formulario = client.get(ligacao, follow=True)
    client.post(formulario.redirect_chain[-1][0], {"new_password1": NOVA, "new_password2": NOVA})

    outro_cliente = Client()
    resposta = outro_cliente.get(ligacao, follow=True)

    assert "Ligação inválida" in resposta.content.decode()


@pytest.mark.django_db
def test_uma_ligacao_invalida_explica_e_oferece_pedir_outra(client):
    resposta = client.get(reverse("recuperar_confirmar", args=["abc", "token-falso"]), follow=True)

    pagina = resposta.content.decode()
    assert "Ligação inválida" in pagina
    assert reverse("recuperar") in pagina


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("palavras", "mensagem"),
    [
        (("12345678", "12345678"), "inteiramente numérica"),
        ((NOVA, "diferente-da-outra-123"), "não coincidem"),
    ],
)
def test_palavras_passe_invalidas_nao_mudam_nada(client, ana, mailoutbox, palavras, mensagem):
    pedir(client)
    formulario = client.get(ligacao_do_email(mailoutbox[0]), follow=True)

    resposta = client.post(
        formulario.redirect_chain[-1][0],
        {"new_password1": palavras[0], "new_password2": palavras[1]},
    )

    assert mensagem in resposta.content.decode()
    ana.refresh_from_db()
    assert ana.check_password(SENHA)
