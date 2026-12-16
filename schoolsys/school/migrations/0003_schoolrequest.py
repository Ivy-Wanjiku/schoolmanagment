from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("school", "0002_superuser_admin_role")]

    operations = [
        migrations.CreateModel(
            name="SchoolRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("school_name", models.CharField(max_length=160)),
                ("town", models.CharField(max_length=120)),
                ("school_type", models.CharField(choices=[("primary", "Primary"), ("junior", "Junior"), ("secondary", "Secondary"), ("other", "Other")], max_length=20)),
                ("contact_name", models.CharField(max_length=120)),
                ("position", models.CharField(max_length=120)),
                ("phone", models.CharField(max_length=15)),
                ("email", models.EmailField(max_length=254)),
                ("learners_estimate", models.PositiveIntegerField(blank=True, null=True)),
                ("message", models.TextField(blank=True, max_length=2000)),
                ("status", models.CharField(choices=[("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected")], default="pending", max_length=10)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
        ),
    ]
