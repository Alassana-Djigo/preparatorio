from pathlib import Path

DEFINICOES = Path(__file__).resolve().parent.parent / "config" / "settings"
HASHER_RAPIDO = "django.contrib.auth.hashers.MD5PasswordHasher"


def test_o_hasher_rapido_so_existe_nas_definicoes_de_teste():
    fora_dos_testes = [
        ficheiro.name
        for ficheiro in DEFINICOES.glob("*.py")
        if ficheiro.name != "test.py" and "MD5PasswordHasher" in ficheiro.read_text("utf-8")
    ]

    assert fora_dos_testes == []


def test_os_testes_correm_com_o_hasher_rapido(settings):
    assert settings.PASSWORD_HASHERS == [HASHER_RAPIDO]
