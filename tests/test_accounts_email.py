import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

User = get_user_model()


@pytest.mark.django_db
def test_nao_ha_dois_utilizadores_com_o_mesmo_email():
    User.objects.create_user("ana", "ana@exemplo.ao", "palavra-passe-de-teste")

    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user("bia", "ana@exemplo.ao", "palavra-passe-de-teste")


@pytest.mark.django_db
def test_o_email_nao_distingue_maiusculas():
    User.objects.create_user("ana", "ana@exemplo.ao", "palavra-passe-de-teste")

    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user("bia", "ANA@Exemplo.AO", "palavra-passe-de-teste")


@pytest.mark.django_db
def test_varios_utilizadores_sem_email_sao_permitidos():
    User.objects.create_user("ana", "", "palavra-passe-de-teste")
    User.objects.create_user("bia", "", "palavra-passe-de-teste")

    assert User.objects.filter(email="").count() == 2


@pytest.mark.django_db
def test_emails_diferentes_sao_permitidos():
    User.objects.create_user("ana", "ana@exemplo.ao", "palavra-passe-de-teste")
    User.objects.create_user("bia", "bia@exemplo.ao", "palavra-passe-de-teste")

    assert User.objects.count() == 2


@pytest.mark.django_db
def test_o_email_repetido_mostra_uma_mensagem_clara():
    User.objects.create_user("ana", "ana@exemplo.ao", "palavra-passe-de-teste")
    repetido = User(username="bia", email="ANA@exemplo.ao", password="x")

    with pytest.raises(ValidationError) as erro:
        repetido.full_clean()

    assert "Já existe uma conta com este email." in str(erro.value)
