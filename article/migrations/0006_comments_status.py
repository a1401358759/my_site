from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('article', '0005_comment_target_index_and_ip'),
    ]

    operations = [
        migrations.AddField(
            model_name='comments',
            name='status',
            field=models.SmallIntegerField(
                choices=[(1, '待审核'), (2, '已通过'), (3, '垃圾评论')],
                db_index=True,
                default=2,
                verbose_name='审核状态',
            ),
        ),
    ]
