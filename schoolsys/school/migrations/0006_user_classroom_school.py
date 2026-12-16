import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("school", "0005_school")]

    operations = [
        migrations.AddField(model_name="user", name="school", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="users", to="school.school")),
        migrations.AddField(model_name="classroom", name="school", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="classrooms", to="school.school")),
        migrations.AddConstraint(
            model_name="user",
            constraint=models.UniqueConstraint(condition=models.Q(("is_superuser", False), ("role", "admin"), ("school__isnull", False)), fields=("school",), name="one_school_admin_account"),
        ),
    ]
