from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('product_management', '0006_add_specification_fields'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='productspecification',
            name='spec_values',
        ),
    ]
