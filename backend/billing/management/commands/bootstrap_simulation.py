import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from billing.models import Issuer, Series, TaxCategory
from platforms.models import Membership, Platform, PlatformIssuer


class Command(BaseCommand):
    help = "Configura una plataforma y un emisor exclusivamente sintéticos, sin contraseñas."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--platform", default="demo", help="Código de la plataforma (slug).")
        parser.add_argument(
            "--enable-issue",
            action="store_true",
            help="Concede simulación únicamente en esta plataforma.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        code = options["platform"]
        if code == "legacy-import":
            raise CommandError(
                "La plataforma histórica requiere asignación manual y revisión; no se inicializa como demo."
            )
        probe = Platform(code=code, name=code)
        try:
            probe.full_clean(validate_unique=False)
        except ValidationError as exc:
            raise CommandError("Código de plataforma inválido.") from exc
        platform, _ = Platform.objects.get_or_create(code=code, defaults={"name": code})
        platform = Platform.objects.select_for_update().get(pk=platform.pk)
        if not platform.active:
            raise CommandError("La plataforma está desactivada; no se reactiva automáticamente.")
        grants = PlatformIssuer.objects.filter(platform=platform)
        if grants.exists():
            if grants.count() != 1:
                raise CommandError(
                    "Esta plataforma tiene varios emisores; requiere configuración explícita."
                )
            grant = grants.select_related("issuer").get()
            if not grant.active:
                raise CommandError(
                    "La concesión del emisor está revocada; no se reactiva automáticamente."
                )
            issuer = grant.issuer
        else:
            issuer = Issuer.objects.create(
                legal_name=f"EMISOR SINTÉTICO {code} — SIN VALIDEZ TRIBUTARIA",
                tax_id=f"000{uuid.uuid4().int % 10**10:010d}",
                address="DIRECCIÓN SINTÉTICA",
                environment="SIMULATION",
            )
            PlatformIssuer.objects.create(platform=platform, issuer=issuer)
        if issuer.environment != "SIMULATION":
            raise CommandError(
                "No se puede inicializar simulación sobre un emisor de otro ambiente."
            )
        Series.objects.get_or_create(
            issuer=issuer,
            environment="SIMULATION",
            document_type="01",
            establishment="001",
            point="001",
        )
        TaxCategory.objects.get_or_create(
            code="DEMO_ZERO",
            defaults={"label": "Categoría sintética 0%, no determina tarifa SRI", "rate": "0.00"},
        )
        finance, _ = Group.objects.get_or_create(name="billing_finance")
        names = [
            "view_document",
            "create_document",
            "edit_document",
            "validate_document",
            "view_issuer",
            "view_taxcategory",
            "view_series",
        ]
        finance.permissions.set(
            Permission.objects.filter(content_type__app_label="billing", codename__in=names)
        )
        issuing, _ = Group.objects.get_or_create(name="billing_issuer")
        issuing.permissions.set(
            Permission.objects.filter(
                content_type__app_label="billing", codename__in=["view_document", "issue_document"]
            )
        )
        user, created = get_user_model().objects.get_or_create(username=options["username"])
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        user.groups.add(finance)
        membership, created = Membership.objects.get_or_create(
            user=user,
            platform=platform,
            defaults={
                "can_read": True,
                "can_create": True,
                "can_edit": True,
                "can_validate": True,
                "can_issue": options["enable_issue"],
            },
        )
        if not membership.active:
            raise CommandError("La membresía está revocada; no se reactiva automáticamente.")
        if options["enable_issue"]:
            user.groups.add(issuing)
            membership.can_issue = True
            membership.save(update_fields=["can_issue"])
        self.stdout.write(
            self.style.SUCCESS(
                f"Plataforma: {code}; X-Platform-ID: {platform.pk}; emisor sintético: {issuer.pk}. Establezca contraseña con changepassword. Sin emisión SRI."
            )
        )
