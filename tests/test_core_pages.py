import re

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse


@pytest.fixture
def pagina(client):
    return client.get(reverse("home")).content.decode()


def test_a_pagina_inicial_diz_o_que_ainda_nao_existe(client, settings):
    settings.REGISTRATION_OPEN = False
    pagina = client.get(reverse("home")).content.decode()

    assert "ainda não há aulas nem simulados" in pagina
    assert "O registo de estudantes ainda não está aberto." in pagina
    assert pagina.count('<span class="estado">Em desenvolvimento</span>') == 6


def test_a_estrutura_da_pagina_e_acessivel(pagina):
    assert '<html lang="pt">' in pagina
    assert 'name="viewport"' in pagina
    assert pagina.index('class="saltar"') < pagina.index("<header")
    assert 'id="conteudo"' in pagina
    assert pagina.count("<h1") == 1


def test_a_pagina_so_liga_a_ficheiros_css_que_existem(pagina):
    ligacoes = re.findall(r'href="/static/([^"]+\.css)"', pagina)

    assert len(ligacoes) == 3
    for ligacao in ligacoes:
        assert finders.find(ligacao), f"em falta: {ligacao}"


@pytest.mark.parametrize("ligada", [False, True])
def test_o_aviso_de_demonstracao_so_aparece_com_a_opcao_ligada(client, settings, ligada):
    settings.SHOW_DEMO_DATA = ligada

    pagina = client.get(reverse("home")).content.decode()

    assert ("Modo de demonstração" in pagina) is ligada


def test_com_o_registo_aberto_a_pagina_inicial_mostra_o_botao(client, settings):
    settings.REGISTRATION_OPEN = True

    pagina = client.get(reverse("home")).content.decode()

    assert f'href="{reverse("registo")}"' in pagina
    assert "O registo de estudantes ainda não está aberto." not in pagina
