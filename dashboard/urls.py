from django.urls import path

from .views import AreaView, DisciplinaView

urlpatterns = [
    path("", AreaView.as_view(), name="area"),
    path("disciplinas/<int:pk>/", DisciplinaView.as_view(), name="disciplina"),
]
