# Generated migration for perceptual_hash field

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('system', '0005_ossfile_file_hash'),
    ]

    operations = [
        migrations.AddField(
            model_name='ossfile',
            name='perceptual_hash',
            field=models.CharField(
                blank=True,
                db_index=True,
                help_text='用于图片相似度检测，支持压缩/缩放/格式转换后的去重',
                max_length=16,
                null=True,
                verbose_name='感知哈希'
            ),
        ),
    ]