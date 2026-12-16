from django.urls import path

from .views import AreaView

urlpatterns = [
    path("", AreaView.as_view(), name="area"),
]
