from rest_framework import serializers
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from common.serializers import StrictSerializer


class MeSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    username = serializers.CharField(read_only=True)
    email = serializers.EmailField(read_only=True)
    permissions = serializers.SerializerMethodField()

    def get_permissions(self, obj) -> list[str]:
        return sorted(obj.get_all_permissions())


class LogoutSerializer(StrictSerializer):
    refresh = serializers.CharField(write_only=True)

    def validate_refresh(self, value):
        try:
            token = RefreshToken(value)
            if str(token["user_id"]) != str(self.context["request"].user.pk):
                raise InvalidToken("El token no pertenece a la sesión actual.")
        except TokenError as exc:
            raise InvalidToken("Token inválido.") from exc
        return token


class StatusSerializer(serializers.Serializer):
    status = serializers.CharField(read_only=True)
