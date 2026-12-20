from rest_framework import generics, serializers

from .models import Membership


class MembershipSerializer(serializers.ModelSerializer):
    platform_id = serializers.UUIDField(read_only=True)
    code = serializers.CharField(source="platform.code", read_only=True)
    name = serializers.CharField(source="platform.name", read_only=True)

    class Meta:
        model = Membership
        fields = [
            "platform_id",
            "code",
            "name",
            "can_read",
            "can_create",
            "can_edit",
            "can_validate",
            "can_issue",
        ]
        read_only_fields = fields


class MyPlatformsView(generics.ListAPIView):
    serializer_class = MembershipSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Membership.objects.none()
        return (
            Membership.objects.filter(user=self.request.user, active=True, platform__active=True)
            .select_related("platform")
            .order_by("platform__code")
        )
