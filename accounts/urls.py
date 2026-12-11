from django.urls import path

from .views import EntrarView, RegistoView, SairView

urlpatterns = [
    path("entrar/", EntrarView.as_view(), name="entrar"),
    path("sair/", SairView.as_view(), name="sair"),
    path("registo/", RegistoView.as_view(), name="registo"),
]
