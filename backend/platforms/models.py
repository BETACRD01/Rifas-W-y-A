import uuid

from django.conf import settings
from django.db import models


class Platform(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.SlugField(max_length=50, unique=True)
    name = models.CharField(max_length=150)
    active = models.BooleanField(default=True)

    class Meta:
        default_permissions = ("view",)


class Membership(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    platform = models.ForeignKey(Platform, on_delete=models.PROTECT)
    active = models.BooleanField(default=True)
    can_read = models.BooleanField(default=False)
    can_create = models.BooleanField(default=False)
    can_edit = models.BooleanField(default=False)
    can_validate = models.BooleanField(default=False)
    can_issue = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "platform"], name="unique_platform_membership")
        ]
        default_permissions = ("view",)


class PlatformIssuer(models.Model):
    platform = models.ForeignKey(Platform, related_name="issuer_grants", on_delete=models.PROTECT)
    issuer = models.ForeignKey(
        "billing.Issuer", related_name="platform_grants", on_delete=models.PROTECT
    )
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["platform", "issuer"], name="unique_platform_issuer")
        ]
        default_permissions = ("view",)
