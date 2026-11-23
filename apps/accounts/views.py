from django.contrib.auth import get_user_model
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import MeSerializer, RegisterSerializer, RoleTokenObtainPairSerializer

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """POST /api/drf/auth/register/ – ашық; қате токен жіберілсе де тіркелуге кедергі болмайды."""
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    authentication_classes = []


class MeView(generics.RetrieveAPIView):
    """GET /api/drf/auth/me/ – ағымдағы қолданушының профилі (JWT керек)."""
    serializer_class = MeSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class RoleTokenObtainPairView(TokenObtainPairView):
    """POST /api/drf/auth/token/ – access + refresh; токен ішінде username және roles бар (12-апта)."""
    serializer_class = RoleTokenObtainPairSerializer
