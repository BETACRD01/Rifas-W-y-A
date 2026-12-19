from axes.handlers.proxy import AxesProxyHandler
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.exceptions import Throttled, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .serializers import LogoutSerializer, MeSerializer


class LoginView(TokenObtainPairView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request, *args, **kwargs):
        # Axes integra authenticate(request=...) de SimpleJWT para registrar fallos.
        if not isinstance(request.data, dict) or not isinstance(request.data.get("username"), str):
            raise ValidationError({"username": "Indique un nombre de usuario válido."})
        username = request.data["username"]
        if not username or len(username) > 150:
            raise ValidationError({"username": "Longitud de usuario inválida."})
        if AxesProxyHandler.is_locked(request, credentials={"username": username}):
            raise Throttled(wait=900, detail="Demasiados intentos de inicio de sesión.")
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            AxesProxyHandler.reset_attempts(username=username, ip_address=request.axes_ip_address)
        return response


class RefreshView(TokenRefreshView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"
    permission_classes = [AllowAny]


class MeView(generics.RetrieveAPIView):
    serializer_class = MeSerializer

    def get_object(self):
        return self.request.user


class LogoutView(generics.GenericAPIView):
    serializer_class = LogoutSerializer

    @extend_schema(responses={204: None})
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.validated_data["refresh"].blacklist()
        return Response(status=status.HTTP_204_NO_CONTENT)
