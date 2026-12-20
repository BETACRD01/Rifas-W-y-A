from uuid import UUID

from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError

from .models import Membership, Platform

PERMISSIONS = {
    "view_document": "can_read",
    "view_issuer": "can_read",
    "view_series": "can_read",
    "view_taxcategory": "can_read",
    "create_document": "can_create",
    "edit_document": "can_edit",
    "validate_document": "can_validate",
    "issue_document": "can_issue",
}


def authorize_platform(actor, platform_id, permission, *, lock=False):
    if not actor.is_active or not actor.has_perm(f"billing.{permission}"):
        raise PermissionDenied("No tiene permiso para esta operación.")
    try:
        identifier = UUID(str(platform_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValidationError(
            {"X-Platform-ID": "Indique el UUID de la plataforma autorizada."}
        ) from exc
    platforms = Platform.objects.filter(active=True)
    if lock:
        platforms = platforms.select_for_update()
    platform = platforms.filter(pk=identifier).first()
    if platform is None:
        raise PermissionDenied("No tiene acceso a la plataforma solicitada.")
    memberships = Membership.objects.filter(user=actor, platform=platform, active=True)
    if lock:
        memberships = memberships.select_for_update()
    membership = memberships.first()
    flag = PERMISSIONS.get(permission)
    if membership is None or flag is None or not getattr(membership, flag):
        raise PermissionDenied("La operación no está habilitada para esta plataforma.")
    return platform


def issuers_for(platform):
    from billing.models import Issuer

    return Issuer.objects.filter(platform_grants__platform=platform, platform_grants__active=True)


def documents_for(platform):
    from billing.models import Document

    return Document.objects.filter(
        platform=platform, issuer_id__in=issuers_for(platform).values("pk")
    )


def scoped_document(platform, document_id, *, lock=False):
    queryset = documents_for(platform)
    if lock:
        queryset = queryset.select_for_update()
    return get_object_or_404(queryset, pk=document_id)
