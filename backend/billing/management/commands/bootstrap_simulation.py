from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from billing.models import Issuer, Series, TaxCategory


class Command(BaseCommand):
    help = "Configura exclusivamente datos sintéticos y roles; no establece contraseñas."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument(
            "--enable-issue",
            action="store_true",
            help="Concede además permiso para solicitar simulación.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        issuer, created = Issuer.objects.get_or_create(
            pk=1,
            defaults={
                "legal_name": "EMISOR DE PRUEBAS — SIN VALIDEZ TRIBUTARIA",
                "tax_id": "0000000000000",
                "address": "DIRECCIÓN SINTÉTICA",
                "environment": "SIMULATION",
            },
        )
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
        issuers, _ = Group.objects.get_or_create(name="billing_issuer")
        issuers.permissions.set(
            Permission.objects.filter(
                content_type__app_label="billing", codename__in=["view_document", "issue_document"]
            )
        )
        user, created = get_user_model().objects.get_or_create(username=options["username"])
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        user.groups.add(finance)
        if options["enable_issue"]:
            user.groups.add(issuers)
        self.stdout.write(
            self.style.SUCCESS(
                "Simulación configurada. Establezca su contraseña con changepassword. No se emiten comprobantes SRI."
            )
        )
