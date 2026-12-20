import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q


class Issuer(models.Model):
    id = models.BigAutoField(primary_key=True)
    legal_name = models.CharField(max_length=200)
    tax_id = models.CharField(
        unique=True, max_length=13, validators=[RegexValidator(r"^[0-9]{13}$")]
    )
    address = models.CharField(max_length=300)
    environment = models.CharField(
        max_length=12,
        choices=[("SIMULATION", "Simulación"), ("SRI_TEST", "Pruebas SRI")],
        default="SIMULATION",
    )

    class Meta:
        default_permissions = ("view",)


class TaxCategory(models.Model):
    code = models.CharField(primary_key=True, max_length=30)
    label = models.CharField(max_length=120)
    rate = models.DecimalField(
        max_digits=5, decimal_places=2, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(rate__gte=0, rate__lte=100), name="tax_rate_range")
        ]
        default_permissions = ("view",)


class Series(models.Model):
    issuer = models.ForeignKey(Issuer, on_delete=models.PROTECT)
    environment = models.CharField(max_length=12)
    document_type = models.CharField(max_length=2, default="01")
    establishment = models.CharField(max_length=3, validators=[RegexValidator(r"^[0-9]{3}$")])
    point = models.CharField(max_length=3, validators=[RegexValidator(r"^[0-9]{3}$")])
    next_number = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["issuer", "environment", "document_type", "establishment", "point"],
                name="unique_series",
            ),
            models.CheckConstraint(
                condition=Q(next_number__gte=1, next_number__lte=1000000000),
                name="series_number_range",
            ),
        ]
        default_permissions = ("view",)


class Document(models.Model):
    class Stage(models.TextChoices):
        DRAFT = "DRAFT", "Borrador"
        VALIDATED = "VALIDATED", "Validado"
        QUEUED = "QUEUED", "En cola de simulación"
        SIMULATED = "SIMULATED", "Simulado — sin validez tributaria"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    platform = models.ForeignKey("platforms.Platform", on_delete=models.PROTECT)
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    issuer = models.ForeignKey(Issuer, on_delete=models.PROTECT)
    series = models.ForeignKey(Series, on_delete=models.PROTECT)
    environment = models.CharField(max_length=12)
    document_type = models.CharField(max_length=2, default="01", editable=False)
    origin_reference = models.CharField(max_length=100)
    currency = models.CharField(max_length=3, default="USD", editable=False)
    buyer = models.JSONField()
    issuer_snapshot = models.JSONField()
    lines = models.JSONField()
    subtotal = models.DecimalField(max_digits=14, decimal_places=2)
    discount = models.DecimalField(max_digits=14, decimal_places=2)
    tax = models.DecimalField(max_digits=14, decimal_places=2)
    total = models.DecimalField(max_digits=14, decimal_places=2)
    calculation_version = models.CharField(max_length=30, default="simulation-line-half-up-v1")
    stage = models.CharField(max_length=12, choices=Stage.choices, default=Stage.DRAFT)
    fiscal_status = models.CharField(max_length=20, default="NOT_SENT", editable=False)
    sequence = models.PositiveIntegerField(null=True, editable=False)
    version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "id"]
        default_permissions = ("view",)
        permissions = [
            ("create_document", "Crear borradores"),
            ("edit_document", "Editar borradores"),
            ("validate_document", "Validar borradores"),
            ("issue_document", "Solicitar simulación"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["platform", "issuer", "environment", "document_type", "origin_reference"],
                name="unique_document_origin",
            ),
            models.UniqueConstraint(
                fields=["series", "sequence"],
                condition=Q(sequence__isnull=False),
                name="unique_document_sequence",
            ),
            models.CheckConstraint(
                condition=Q(total__gte=0, subtotal__gte=0, discount__gte=0, tax__gte=0),
                name="document_nonnegative_totals",
            ),
            models.CheckConstraint(
                condition=Q(sequence__isnull=True) | Q(sequence__gte=1, sequence__lte=999999999),
                name="document_sequence_range",
            ),
        ]


class IdempotencyRecord(models.Model):
    platform = models.ForeignKey("platforms.Platform", on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    operation = models.CharField(max_length=100)
    key = models.CharField(max_length=256)
    payload_hash = models.CharField(max_length=64)
    document = models.ForeignKey(Document, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["platform", "operation", "key"], name="unique_idempotency"
            )
        ]
        default_permissions = ()
