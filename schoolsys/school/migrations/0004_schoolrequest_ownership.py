from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("school", "0003_schoolrequest")]

    operations = [
        migrations.AddField(
            model_name="schoolrequest",
            name="ownership",
            field=models.CharField(choices=[("public", "Public"), ("private", "Private")], default="public", max_length=10),
            preserve_default=False,
        ),
    ]
