# Generated migration for file_hash field

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('system', '0004_add_thumbnail_to_ossfile'),
    ]

    operations = [
        migrations.AddField(
            model_name='ossfile',
            name='file_hash',
            field=models.CharField(
                blank=True,
                db_index=True,
                help_text='用于文件去重和秒传',
                max_length=64,
                null=True,
                verbose_name='文件MD5哈希'
            ),
        ),
    ]