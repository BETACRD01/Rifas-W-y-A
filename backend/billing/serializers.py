from decimal import Decimal

from rest_framework import serializers

from common.serializers import StrictSerializer

from .models import Document, Issuer, Series, TaxCategory


class DecimalStringField(serializers.DecimalField):
    def to_internal_value(self, data):
        if not isinstance(data, str):
            self.fail("invalid")
        return super().to_internal_value(data)


class BuyerSerializer(StrictSerializer):
    identification_type = serializers.ChoiceField(choices=["TEST", "CEDULA", "RUC", "PASSPORT"])
    identification = serializers.CharField(max_length=30)
    name = serializers.CharField(max_length=200)
    email = serializers.EmailField(max_length=254)
    address = serializers.CharField(max_length=300)

    def validate(self, attrs):
        kind, value = attrs["identification_type"], attrs["identification"]
        expected = {"CEDULA": 10, "RUC": 13}.get(kind)
        if expected and (not value.isascii() or not value.isdigit() or len(value) != expected):
            raise serializers.ValidationError(
                {"identification": "Longitud/formato de identificación inválidos."}
            )
        return attrs


class LineSerializer(StrictSerializer):
    code = serializers.CharField(max_length=30)
    description = serializers.CharField(max_length=300)
    quantity = DecimalStringField(max_digits=12, decimal_places=6, min_value=Decimal("0.000001"))
    unit_price = DecimalStringField(max_digits=12, decimal_places=6, min_value=Decimal("0"))
    discount = DecimalStringField(
        max_digits=14, decimal_places=2, min_value=Decimal("0"), default=Decimal("0.00")
    )
    tax_code = serializers.CharField(max_length=30)


class DraftSerializer(StrictSerializer):
    origin_reference = serializers.CharField(max_length=100)
    series_id = serializers.IntegerField(min_value=1)
    currency = serializers.ChoiceField(choices=["USD"], default="USD")
    buyer = BuyerSerializer()
    lines = LineSerializer(many=True, allow_empty=False, max_length=100)


class ReplaceDraftSerializer(StrictSerializer):
    version = serializers.IntegerField(min_value=1)
    buyer = BuyerSerializer()
    lines = LineSerializer(many=True, allow_empty=False, max_length=100)


class VersionSerializer(StrictSerializer):
    version = serializers.IntegerField(min_value=1)


class DocumentSerializer(serializers.ModelSerializer):
    platform_id = serializers.UUIDField(read_only=True)
    issuer_id = serializers.IntegerField(read_only=True)
    is_simulation = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            "id",
            "platform_id",
            "issuer_id",
            "origin_reference",
            "series_id",
            "environment",
            "document_type",
            "currency",
            "buyer",
            "issuer_snapshot",
            "lines",
            "subtotal",
            "discount",
            "tax",
            "total",
            "calculation_version",
            "stage",
            "fiscal_status",
            "sequence",
            "version",
            "is_simulation",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_is_simulation(self, obj) -> bool:
        return obj.environment == "SIMULATION"


class IssuerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Issuer
        fields = ["id", "legal_name", "tax_id", "address", "environment"]
        read_only_fields = fields


class TaxSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxCategory
        fields = ["code", "label", "rate"]
        read_only_fields = fields


class AuditSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    action = serializers.CharField(read_only=True)
    metadata = serializers.JSONField(read_only=True)
    request_id = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)


class SeriesSerializer(serializers.ModelSerializer):
    issuer_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Series
        fields = ["id", "issuer_id", "environment", "document_type", "establishment", "point"]
        read_only_fields = fields
