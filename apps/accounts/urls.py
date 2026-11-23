from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

app_name = "accounts_api"

urlpatterns = [
    path("register/", views.RegisterView.as_view(), name="register"),
    path("token/", views.RoleTokenObtainPairView.as_view(), name="token"),        # access + refresh алу (токенде рөлдер бар)
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),     # access жаңарту
    path("me/", views.MeView.as_view(), name="me"),
]
