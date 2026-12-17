import re
from pathlib import Path

import pytest
from django.urls import reverse

RAIZ = Path(__file__).resolve().parent.parent
ILUSTRACAO = RAIZ / "core" / "templates" / "core" / "ilustracao_caderno.html"
ESTATICOS = RAIZ / "core" / "static" / "core" / "css"


def variaveis_usadas(texto):
    return set(re.findall(r"var\((--[a-z0-9-]+)", texto))


def test_a_ilustracao_so_usa_cores_do_projeto():
    texto = ILUSTRACAO.read_text(encoding="utf-8")

    assert re.findall(r"#[0-9a-fA-F]{3,8}\b", texto) == []
    assert "rgb(" not in texto


def test_o_css_e_a_ilustracao_so_usam_variaveis_definidas_nos_tokens():
    tokens = (ESTATICOS / "tokens.css").read_text("utf-8")
    definidas = set(re.findall(r"(--[a-z0-9-]+)\s*:", tokens))
    usadas = variaveis_usadas(ILUSTRACAO.read_text("utf-8"))
    for ficheiro in ("base.css", "fonts.css"):
        usadas |= variaveis_usadas((ESTATICOS / ficheiro).read_text("utf-8"))

    assert usadas - definidas == set()


def test_a_ilustracao_so_anima_se_a_pessoa_nao_pediu_menos_movimento():
    texto = ILUSTRACAO.read_text(encoding="utf-8")
    antes, _, depois = texto.partition("@media (prefers-reduced-motion: no-preference)")

    assert depois, "falta o bloco do movimento"
    assert "animation" not in antes
    assert "animation" in depois


def test_a_ilustracao_e_decorativa_e_leve():
    texto = ILUSTRACAO.read_text(encoding="utf-8")

    assert 'aria-hidden="true"' in texto
    assert 'focusable="false"' in texto
    assert len(texto.encode("utf-8")) < 6000


def test_a_ilustracao_so_aparece_em_ecras_largos():
    css = (ESTATICOS / "base.css").read_text(encoding="utf-8")

    assert re.search(r"\.ilustracao \{\s*display: none;", css)
    assert re.search(r"@media \(min-width: 60rem\) \{[^@]*\.ilustracao \{\s*display: block;", css)


@pytest.mark.django_db
def test_entrar_e_criar_conta_mostram_a_ilustracao(client, settings):
    settings.REGISTRATION_OPEN = True

    for nome in ("entrar", "registo"):
        pagina = client.get(reverse(nome)).content.decode()
        assert 'class="ilustracao"' in pagina
        assert 'class="caderno"' in pagina


@pytest.mark.django_db
def test_o_registo_fechado_nao_leva_ilustracao(client, settings):
    settings.REGISTRATION_OPEN = False

    pagina = client.get(reverse("registo")).content.decode()

    assert "caderno" not in pagina
