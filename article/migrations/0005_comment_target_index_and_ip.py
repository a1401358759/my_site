from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("article", "0004_auto_20210209_1346"),
    ]

    operations = [
        migrations.AlterField(
            model_name="comments",
            name="ip_address",
            field=models.CharField(blank=True, max_length=45, null=True),
        ),
        migrations.AlterField(
            model_name="comments",
            name="target",
            field=models.CharField(
                blank=True, db_index=True, max_length=100, null=True
            ),
        ),
    ]
