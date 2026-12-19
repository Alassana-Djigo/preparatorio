import ast
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

# Quem pode importar quem (ver docs/arquitetura.md). Cada módulo pode importar-se a si próprio.
DEPENDENCIAS = {
    "core": set(),
    "accounts": set(),
    "academics": set(),
    "content": {"academics"},
    "dashboard": {"accounts", "academics", "content"},
}
MODULOS = set(DEPENDENCIAS)


def modulos_importados(ficheiro):
    arvore = ast.parse(ficheiro.read_text(encoding="utf-8"))
    nomes = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            nomes.update(alias.name.split(".")[0] for alias in no.names)
        elif isinstance(no, ast.ImportFrom) and no.level == 0 and no.module:
            nomes.add(no.module.split(".")[0])
    return nomes & MODULOS


@pytest.mark.parametrize("modulo", sorted(DEPENDENCIAS))
def test_cada_modulo_so_depende_do_que_a_arquitetura_permite(modulo):
    permitidos = DEPENDENCIAS[modulo] | {modulo}
    infratores = {}
    for ficheiro in (RAIZ / modulo).rglob("*.py"):
        if "migrations" in ficheiro.parts:
            continue
        indevidos = modulos_importados(ficheiro) - permitidos
        if indevidos:
            infratores[str(ficheiro.relative_to(RAIZ))] = sorted(indevidos)

    assert infratores == {}


def test_todos_os_modulos_do_projeto_estao_declarados():
    presentes = {ficheiro.parent.name for ficheiro in RAIZ.glob("*/apps.py")}

    assert presentes == MODULOS
