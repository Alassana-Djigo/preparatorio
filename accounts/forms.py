from django import forms
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm, UserCreationForm

from .models import User

DICA_PALAVRA_PASSE = "Mínimo de 8 caracteres."


class RegistoForm(UserCreationForm):
    email = forms.EmailField(
        label="Email",
        help_text="Serve para recuperares a palavra-passe.",
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Nome de utilizador"
        self.fields["username"].help_text = ""
        self.fields["password1"].label = "Palavra-passe"
        self.fields["password1"].help_text = DICA_PALAVRA_PASSE
        self.fields["password2"].label = "Confirmar palavra-passe"
        self.fields["password2"].help_text = ""

    def validate_password_for_user(self, user, password_field_name="password1"):
        # As regras aparecem debaixo da primeira caixa, onde a pessoa escreve.
        super().validate_password_for_user(user, "password1")

    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Já existe uma conta com este email.")
        return email


class EntrarForm(AuthenticationForm):
    """Entrada com o nome de utilizador. A mensagem de erro não revela qual dos dados falhou."""

    error_messages = {
        "invalid_login": "Nome de utilizador ou palavra-passe incorretos.",
        "inactive": "Nome de utilizador ou palavra-passe incorretos.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Nome de utilizador"
        self.fields["password"].label = "Palavra-passe"


class NovaPalavraPasseForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].label = "Nova palavra-passe"
        self.fields["new_password1"].help_text = DICA_PALAVRA_PASSE
        self.fields["new_password2"].label = "Confirmar a nova palavra-passe"
        self.fields["new_password2"].help_text = ""

    def validate_password_for_user(self, user, password_field_name="new_password1"):
        # As regras aparecem debaixo da primeira caixa, onde a pessoa escreve.
        super().validate_password_for_user(user, "new_password1")
