import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import get_default_password_validators
from django.urls import reverse

from accounts.validators import MinimumLengthPt

User = get_user_model()
SENHA = "uma-palavra-passe-longa-123"

# Cada palavra-passe falha primeiro numa regra diferente, pela ordem em que são mostradas.
CASOS = [
    ("abc", "muito curta"),
    ("12345678", "inteiramente numérica"),
    ("qwertyuiop", "muito comum"),
]


def dados(senha, username="ana"):
    return {
        "username": username,
        "email": "ana@exemplo.ao",
        "password1": senha,
        "password2": senha,
    }


@pytest.fixture(autouse=True)
def abertas(settings):
    settings.REGISTRATION_OPEN = True
    settings.PASSWORD_RESET_ENABLED = True


@pytest.mark.django_db
def test_o_registo_mostra_so_uma_dica_curta_e_nao_a_lista_das_regras(client):
    pagina = client.get(reverse("registo")).content.decode()

    assert "Mínimo de 8 caracteres." in pagina
    assert "não pode ser muito similar" not in pagina
    assert "<li>" not in pagina.split('id="titulo-registo"')[1].split("</form>")[0]


def test_a_dica_diz_o_minimo_que_a_regra_exige():
    regra = next(v for v in get_default_password_validators() if isinstance(v, MinimumLengthPt))

    assert regra.min_length == 8


@pytest.mark.django_db
@pytest.mark.parametrize(("senha", "mensagem"), CASOS)
def test_o_registo_mostra_so_a_primeira_regra_que_falha_debaixo_da_primeira_caixa(
    client, senha, mensagem
):
    resposta = client.post(reverse("registo"), dados(senha))

    pagina = resposta.content.decode()
    assert resposta.status_code == 200
    assert mensagem in pagina
    assert pagina.count("Erro:") == 1
    assert pagina.index(mensagem) < pagina.index("Confirmar palavra-passe")
    assert not User.objects.exists()


@pytest.mark.django_db
def test_corrigida_uma_regra_aparece_a_seguinte(client):
    primeira = client.post(reverse("registo"), dados("abc")).content.decode()
    segunda = client.post(reverse("registo"), dados("12345678")).content.decode()
    terceira = client.post(reverse("registo"), dados("qwertyuiop")).content.decode()

    assert "muito curta" in primeira
    assert "inteiramente numérica" not in primeira
    assert "inteiramente numérica" in segunda
    assert "muito comum" not in segunda
    assert "muito comum" in terceira


@pytest.mark.django_db
def test_uma_palavra_passe_boa_e_aceite(client):
    resposta = client.post(reverse("registo"), dados("tigre-azul-87"))

    assert resposta.status_code == 302
    assert User.objects.filter(username="ana").exists()


@pytest.mark.django_db
@pytest.mark.parametrize(("senha", "mensagem"), CASOS)
def test_a_recuperacao_tambem_mostra_uma_regra_de_cada_vez(client, mailoutbox, senha, mensagem):
    User.objects.create_user("ana", "ana@exemplo.ao", SENHA)
    client.post(reverse("recuperar"), {"email": "ana@exemplo.ao"})
    ligacao = mailoutbox[0].body.split("http://testserver")[1].split()[0]
    formulario = client.get(ligacao, follow=True)

    resposta = client.post(
        formulario.redirect_chain[-1][0], {"new_password1": senha, "new_password2": senha}
    )

    pagina = resposta.content.decode()
    assert mensagem in pagina
    assert pagina.count("Erro:") == 1
    assert pagina.index(mensagem) < pagina.index("Confirmar a nova palavra-passe")


@pytest.mark.django_db
def test_a_regra_da_semelhanca_aparece_depois_das_outras(client):
    resposta = client.post(reverse("registo"), dados("tigre-azul-1", username="tigre-azul"))

    pagina = resposta.content.decode()
    assert "muito semelhante" in pagina
    assert pagina.count("Erro:") == 1
