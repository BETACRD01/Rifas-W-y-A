import django.db.models.deletion
from django.core.management.color import no_style
from django.db import migrations, models


def backfill(apps, schema_editor):
    alias = schema_editor.connection.alias
    Platform = apps.get_model("platforms", "Platform")
    Grant = apps.get_model("platforms", "PlatformIssuer")
    Issuer = apps.get_model("billing", "Issuer")
    Document = apps.get_model("billing", "Document")
    Record = apps.get_model("billing", "IdempotencyRecord")
    # Historial sin plataforma conocida: cuarentena inactiva, sin membresías automáticas.
    legacy, _ = Platform.objects.using(alias).get_or_create(
        code="legacy-import",
        defaults={"name": "Historial previo a separación de plataformas", "active": False},
    )
    Document.objects.using(alias).filter(platform__isnull=True).update(platform_id=legacy.pk)
    for issuer_id in Issuer.objects.using(alias).values_list("pk", flat=True):
        Grant.objects.using(alias).get_or_create(platform_id=legacy.pk, issuer_id=issuer_id)
    for record in Record.objects.using(alias).filter(platform__isnull=True).iterator():
        # Antes la clave era por actor: preservar dos claves iguales de actores distintos.
        record.platform_id = legacy.pk
        record.key = f"legacy:{record.actor_id}:{record.key}"
        record.save(using=alias, update_fields=["platform", "key"])
    for statement in schema_editor.connection.ops.sequence_reset_sql(no_style(), [Issuer]):
        schema_editor.execute(statement)


class Migration(migrations.Migration):
    dependencies = [("billing", "0003_document_platform_idempotencyrecord_platform_and_more")]
    operations = [
        migrations.RunPython(backfill),
        migrations.AlterField(
            model_name="document",
            name="platform",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, to="platforms.platform"
            ),
        ),
        migrations.AlterField(
            model_name="idempotencyrecord",
            name="platform",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, to="platforms.platform"
            ),
        ),
    ]
