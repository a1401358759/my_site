from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("article", "0007_alter_article_id_alter_articlemanager_id_and_more"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="article",
            index=models.Index(
                fields=["status", "publish_time"], name="art_status_pub_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="article",
            index=models.Index(fields=["status", "count"], name="art_status_count_idx"),
        ),
    ]
