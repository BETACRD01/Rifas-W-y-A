from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from audit.models import AuditEvent

from . import services
from .models import Document, Issuer, Series, TaxCategory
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
        required = self.permission_map.get(self.action)
        if required and not request.user.has_perm(f"billing.{required}"):
            raise PermissionDenied("No tiene permiso para esta operación.")

    def get_queryset(self):
        queryset = Document.objects.all()
        if not self.request.user.has_perm("billing.view_document"):
            return queryset.none()
        # Lectura global solo con permiso explícito de finanzas. Aún no hay participantes/compras.
        for field in ("stage", "origin_reference"):
            if value := self.request.query_params.get(field):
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
        )
        return Response(DocumentSerializer(document).data, status=201 if created else 200)

    @extend_schema(responses={200: DocumentSerializer})
    def partial_update(self, request, pk=None):
        document = self.get_object()
        # PATCH es reemplazo completo de comprador/líneas con versión obligatoria.
        serializer = self.get_serializer(data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        document = services.replace_draft(
            request.user, document.pk, serializer.validated_data, request.request_id
        )
        return Response(DocumentSerializer(document).data)

    @extend_schema(responses={200: DocumentSerializer})
    @action(detail=True, methods=["post"], url_path="validate")
    def validate(self, request, pk=None):
        document = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = services.validate_draft(
            request.user, document.pk, serializer.validated_data["version"], request.request_id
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


class IssuerView(generics.RetrieveAPIView):
    serializer_class = IssuerSerializer

    def get_object(self):
        if not self.request.user.has_perm("billing.view_issuer"):
            raise PermissionDenied()
        return get_object_or_404(Issuer, pk=1)


class TaxView(generics.ListAPIView):
    serializer_class = TaxSerializer

    def get_queryset(self):
        if not self.request.user.has_perm("billing.view_taxcategory"):
            raise PermissionDenied()
        return TaxCategory.objects.filter(active=True).order_by("code")


class SeriesView(generics.ListAPIView):
    serializer_class = SeriesSerializer

    def get_queryset(self):
        if not self.request.user.has_perm("billing.view_series"):
            raise PermissionDenied()
        return Series.objects.order_by("pk")
