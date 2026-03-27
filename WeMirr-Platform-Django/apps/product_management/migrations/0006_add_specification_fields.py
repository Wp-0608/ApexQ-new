from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('product_management', '0005_remove_product_code'),
    ]

    operations = [
        migrations.AddField(
            model_name='productspecification',
            name='length',
            field=models.DecimalField(
                max_digits=10,
                decimal_places=2,
                null=True,
                blank=True,
                verbose_name='长度',
                help_text='单位：毫米(MM)',
            ),
        ),
        migrations.AddField(
            model_name='productspecification',
            name='width',
            field=models.DecimalField(
                max_digits=10,
                decimal_places=2,
                null=True,
                blank=True,
                verbose_name='宽度',
                help_text='单位：毫米(MM)',
            ),
        ),
        migrations.AddField(
            model_name='productspecification',
            name='thickness',
            field=models.DecimalField(
                max_digits=10,
                decimal_places=2,
                null=True,
                blank=True,
                verbose_name='厚度',
                help_text='单位：毫米(MM)',
            ),
        ),
        migrations.AddField(
            model_name='productspecification',
            name='dimension_unit',
            field=models.CharField(
                max_length=10,
                default='MM',
                verbose_name='尺寸单位',
            ),
        ),
        migrations.AddField(
            model_name='productspecification',
            name='unit_price',
            field=models.DecimalField(
                max_digits=10,
                decimal_places=2,
                default=300,
                verbose_name='单价',
                help_text='每平方单位价格，默认300',
            ),
        ),
        migrations.AddField(
            model_name='productspecification',
            name='process_notes',
            field=models.TextField(
                null=True,
                blank=True,
                verbose_name='工艺备注',
            ),
        ),
        migrations.AlterField(
            model_name='productspecification',
            name='cost_price',
            field=models.DecimalField(
                max_digits=10,
                decimal_places=2,
                default=0,
                verbose_name='成本价',
            ),
        ),
    ]
