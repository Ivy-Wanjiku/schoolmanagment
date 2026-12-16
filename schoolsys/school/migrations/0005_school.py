import school.models
from django.db import migrations, models
import django.db.models.deletion


def create_schools_for_approved_requests(apps, schema_editor):
    SchoolRequest = apps.get_model("school", "SchoolRequest")
    School = apps.get_model("school", "School")
    database = schema_editor.connection.alias
    for request in SchoolRequest.objects.using(database).filter(status="approved").iterator():
        School.objects.using(database).get_or_create(
            request_id=request.pk,
            defaults={
                "name": request.school_name,
                "town": request.town,
                "level": request.school_type,
                "ownership": request.ownership,
                "contact_name": request.contact_name,
                "position": request.position,
                "phone": request.phone,
                "email": request.email,
            },
        )


class Migration(migrations.Migration):
    dependencies = [("school", "0004_schoolrequest_ownership")]

    operations = [
        migrations.CreateModel(
            name="School",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(default=school.models.generate_school_code, editable=False, max_length=8, unique=True)),
                ("name", models.CharField(max_length=160)),
                ("town", models.CharField(max_length=120)),
                ("level", models.CharField(choices=[("primary", "Primary"), ("junior", "Junior"), ("secondary", "Secondary"), ("other", "Other")], max_length=20)),
                ("ownership", models.CharField(choices=[("public", "Public"), ("private", "Private")], max_length=10)),
                ("contact_name", models.CharField(max_length=120)),
                ("position", models.CharField(max_length=120)),
                ("phone", models.CharField(max_length=15)),
                ("email", models.EmailField(max_length=254)),
                ("status", models.CharField(choices=[("active", "Active"), ("suspended", "Suspended")], default="active", max_length=10)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("request", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="school", to="school.schoolrequest")),
            ],
        ),
        migrations.RunPython(create_schools_for_approved_requests, migrations.RunPython.noop),
    ]
