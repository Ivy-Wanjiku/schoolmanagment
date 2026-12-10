from django.db import migrations


def assign_admin_role_to_superusers(apps, schema_editor):
    User = apps.get_model("school", "User")
    User.objects.filter(is_superuser=True).exclude(role="admin").update(role="admin")


def reverse_admin_role(apps, schema_editor):
    User = apps.get_model("school", "User")
    User.objects.filter(is_superuser=True, role="admin").update(role="")


class Migration(migrations.Migration):
    dependencies = [("school", "0001_initial")]

    operations = [migrations.RunPython(assign_admin_role_to_superusers, reverse_admin_role)]
