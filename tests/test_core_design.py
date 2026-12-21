import re
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders

PALETA = {
    "cor-fundo": "#f7f6f2",
    "cor-superficie": "#ffffff",
    "cor-texto": "#202824",
    "cor-texto-suave": "#66716b",
    "cor-destaque": "#176b55",
    "cor-destaque-escuro": "#125a47",
    "cor-destaque-suave": "#e8f1ec",
    "cor-borda": "#dfe4df",
    "cor-aviso": "#b7791f",
    "cor-erro": "#b54747",
}


def ler(caminho_estatico):
    return Path(finders.find(caminho_estatico)).read_text(encoding="utf-8")


def cores_do_css():
    return dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})\s*;", ler("core/css/tokens.css")))


def luminancia(cor):
    canais = [int(cor[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in canais)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(cor_a, cor_b):
    claro, escuro = sorted((luminancia(cor_a), luminancia(cor_b)), reverse=True)
    return (claro + 0.05) / (escuro + 0.05)


def test_as_variaveis_de_cor_seguem_a_paleta_do_sistema_de_design():
    assert cores_do_css() == PALETA


@pytest.mark.parametrize(
    ("texto", "fundo"),
    [
        ("cor-texto", "cor-fundo"),
        ("cor-texto", "cor-superficie"),
        ("cor-texto", "cor-destaque-suave"),
        ("cor-texto-suave", "cor-fundo"),
        ("cor-texto-suave", "cor-superficie"),
        ("cor-destaque", "cor-fundo"),
        ("cor-destaque", "cor-superficie"),
        ("cor-destaque-escuro", "cor-fundo"),
        ("cor-erro", "cor-fundo"),
        ("cor-erro", "cor-superficie"),
        ("#ffffff", "cor-destaque"),
        ("#ffffff", "cor-destaque-escuro"),
    ],
)
def test_os_pares_de_texto_cumprem_o_contraste_aa(texto, fundo):
    cores = cores_do_css()
    cor_texto = cores.get(texto, texto)
    cor_fundo = cores.get(fundo, fundo)

    assert contraste(cor_texto, cor_fundo) >= 4.5, f"{texto} sobre {fundo}"


def test_o_anel_de_foco_tem_contraste_suficiente_com_o_fundo():
    cores = cores_do_css()

    assert contraste(cores["cor-destaque"], cores["cor-fundo"]) >= 3


def test_a_cor_de_aviso_so_se_usa_em_bordas():
    css = ler("core/css/base.css")
    propriedades = re.findall(r"([a-z-]+):[^;]*var\(--cor-aviso\)", css)

    assert propriedades, "o aviso de demonstração deveria usar a cor de aviso"
    assert all(propriedade.startswith("border") for propriedade in propriedades)


def test_o_contorno_dos_campos_usa_o_texto_suave_e_nao_a_borda():
    css = ler("core/css/base.css")
    regra = re.search(r"\.campo input \{([^}]*)\}", css)

    assert regra, "não encontrei a regra dos campos"
    assert "border: 1px solid var(--cor-texto-suave)" in regra.group(1)
    assert "--cor-borda" not in regra.group(1)


def test_os_alvos_de_toque_da_navegacao_tem_44px():
    css = ler("core/css/base.css")
    ligacoes = re.search(r"nav a:not\(\.botao\) \{([^}]*)\}", css)
    sair = re.search(r"\.sair button \{([^}]*)\}", css)

    assert ligacoes, "não encontrei a regra das ligações da navegação"
    assert sair, "não encontrei a regra do botão de sair"
    assert "min-height: 44px" in ligacoes.group(1)
    assert "min-height: 44px" in sair.group(1)


def test_o_bloco_principal_nao_mostra_contorno_de_foco():
    css = ler("core/css/base.css")

    assert re.search(r'main\[tabindex="-1"\]:focus \{\s*outline: none;', css)
    assert re.search(r":focus-visible \{\s*outline: 2px solid var\(--cor-destaque\);", css)
