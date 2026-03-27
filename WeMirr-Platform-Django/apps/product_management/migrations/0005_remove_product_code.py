from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('product_management', '0004_update_product_model'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='product',
            name='product_code',
        ),
    ]
