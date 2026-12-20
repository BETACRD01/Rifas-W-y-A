from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from audit.models import AuditEvent
from platforms.access import authorize_platform, documents_for, issuers_for

from . import services
from .models import Document, Series, TaxCategory
from .serializers import (
    AuditSerializer,
    DocumentSerializer,
    DraftSerializer,
    IssuerSerializer,
    ReplaceDraftSerializer,
    SeriesSerializer,
    TaxSerializer,
    VersionSerializer,
)

IDEMPOTENCY = OpenApiParameter(
    name="Idempotency-Key", type=str, location=OpenApiParameter.HEADER, required=True
)


PLATFORM = OpenApiParameter(
    name="X-Platform-ID",
    type={"type": "string", "format": "uuid"},
    location=OpenApiParameter.HEADER,
    required=True,
    description="Plataforma autorizada para el usuario; no concede acceso por sí sola.",
)


@extend_schema(parameters=[PLATFORM])
class DocumentViewSet(viewsets.GenericViewSet):
    serializer_class = DocumentSerializer
    http_method_names = ["get", "post", "patch", "head", "options"]
    permission_map = {
        "list": "view_document",
        "retrieve": "view_document",
        "events": "view_document",
        "create": "create_document",
        "partial_update": "edit_document",
        "validate": "validate_document",
        "issue": "issue_document",
    }

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        required = self.permission_map.get(self.action, "view_document")
        self.platform = authorize_platform(
            request.user, request.headers.get("X-Platform-ID"), required
        )

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Document.objects.none()
        queryset = documents_for(self.platform)
        for field in ("stage", "origin_reference", "issuer_id"):
            if value := self.request.query_params.get(field):
                if field == "issuer_id":
                    try:
                        value = int(value)
                    except ValueError as exc:
                        raise ValidationError({"issuer_id": "Identificador inválido."}) from exc
                queryset = queryset.filter(**{field: value})
        return queryset

    def get_serializer_class(self):
        return {
            "create": DraftSerializer,
            "partial_update": ReplaceDraftSerializer,
            "validate": VersionSerializer,
            "issue": VersionSerializer,
            "events": AuditSerializer,
        }.get(self.action, DocumentSerializer)

    def list(self, request):
        page = self.paginate_queryset(self.get_queryset())
        return self.get_paginated_response(DocumentSerializer(page, many=True).data)

    def retrieve(self, request, pk=None):
        return Response(DocumentSerializer(self.get_object()).data)

    @extend_schema(
        parameters=[IDEMPOTENCY], responses={201: DocumentSerializer, 200: DocumentSerializer}
    )
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document, created = services.create_draft(
            request.user,
            serializer.validated_data,
            request.headers.get("Idempotency-Key"),
            request.request_id,
            platform_id=self.platform.pk,
        )
        return Response(DocumentSerializer(document).data, status=201 if created else 200)

    @extend_schema(responses={200: DocumentSerializer})
    def partial_update(self, request, pk=None):
        document = self.get_object()
        # PATCH es reemplazo completo de comprador/líneas con versión obligatoria.
        serializer = self.get_serializer(data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        document = services.replace_draft(
            request.user,
            document.pk,
            serializer.validated_data,
            request.request_id,
            platform_id=self.platform.pk,
        )
        return Response(DocumentSerializer(document).data)

    @extend_schema(responses={200: DocumentSerializer})
    @action(detail=True, methods=["post"], url_path="validate")
    def validate(self, request, pk=None):
        document = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = services.validate_draft(
            request.user,
            document.pk,
            serializer.validated_data["version"],
            request.request_id,
            platform_id=self.platform.pk,
        )
        return Response(DocumentSerializer(document).data)

    @extend_schema(parameters=[IDEMPOTENCY], responses={202: DocumentSerializer})
    @action(detail=True, methods=["post"])
    def issue(self, request, pk=None):
        document = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = services.issue_simulation(
            request.user,
            document.pk,
            serializer.validated_data["version"],
            request.headers.get("Idempotency-Key"),
            request.request_id,
            platform_id=self.platform.pk,
        )
        response = Response(DocumentSerializer(document).data, status=status.HTTP_202_ACCEPTED)
        response["Location"] = f"/api/v1/billing/documents/{document.pk}/"
        return response

    @extend_schema(responses={200: AuditSerializer(many=True)})
    @action(detail=True, methods=["get"])
    def events(self, request, pk=None):
        document = self.get_object()
        page = self.paginate_queryset(AuditEvent.objects.filter(document=document))
        return self.get_paginated_response(AuditSerializer(page, many=True).data)


class PlatformReadMixin:
    required_permission = None

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self.platform = authorize_platform(
            request.user, request.headers.get("X-Platform-ID"), self.required_permission
        )


@extend_schema(parameters=[PLATFORM])
class IssuersView(PlatformReadMixin, generics.ListAPIView):
    serializer_class = IssuerSerializer
    required_permission = "view_issuer"

    def get_queryset(self):
        return issuers_for(self.platform).order_by("pk")


@extend_schema(parameters=[PLATFORM, OpenApiParameter("issuer_id", int)])
class IssuerView(PlatformReadMixin, generics.RetrieveAPIView):
    serializer_class = IssuerSerializer
    required_permission = "view_issuer"

    def get_object(self):
        queryset = issuers_for(self.platform)
        identifier = self.request.query_params.get("issuer_id")
        if identifier is not None:
            try:
                identifier = int(identifier)
            except ValueError as exc:
                raise ValidationError({"issuer_id": "Identificador inválido."}) from exc
            return get_object_or_404(queryset, pk=identifier)
        if queryset.count() != 1:
            raise ValidationError(
                {"issuer_id": "Consulte /billing/issuers/ y seleccione un emisor autorizado."}
            )
        return queryset.get()


@extend_schema(parameters=[PLATFORM])
class TaxView(PlatformReadMixin, generics.ListAPIView):
    serializer_class = TaxSerializer
    required_permission = "view_taxcategory"

    def get_queryset(self):
        return TaxCategory.objects.filter(active=True).order_by("code")


@extend_schema(parameters=[PLATFORM])
class SeriesView(PlatformReadMixin, generics.ListAPIView):
    serializer_class = SeriesSerializer
    required_permission = "view_series"

    def get_queryset(self):
        return Series.objects.filter(
            issuer_id__in=issuers_for(self.platform).values("pk")
        ).order_by("pk")
