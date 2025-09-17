# Generated manually for order_index fields

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('management', '0007_stockusage_usagetemplate'),
    ]

    operations = [
        migrations.AddField(
            model_name='supplier',
            name='order_index',
            field=models.PositiveIntegerField(default=0, help_text='Order in dropdown'),
        ),
        migrations.AddField(
            model_name='jobsize',
            name='order_index',
            field=models.PositiveIntegerField(default=0, help_text='Order in dropdown'),
        ),
        migrations.AddField(
            model_name='papers',
            name='order_index',
            field=models.PositiveIntegerField(default=0, help_text='Order in dropdown'),
        ),
        migrations.AddField(
            model_name='stock',
            name='order_index',
            field=models.PositiveIntegerField(default=0, help_text='Order in dropdown'),
        ),
        migrations.AlterModelOptions(
            name='supplier',
            options={'ordering': ['order_index', 'name']},
        ),
        migrations.AlterModelOptions(
            name='jobsize',
            options={'ordering': ['order_index', 'name'], 'verbose_name': 'Job Size', 'verbose_name_plural': 'Job Sizes'},
        ),
        migrations.AlterModelOptions(
            name='papers',
            options={'ordering': ['order_index', 'name'], 'verbose_name': 'Paper', 'verbose_name_plural': 'Papers'},
        ),
        migrations.AlterModelOptions(
            name='stock',
            options={'ordering': ['order_index', 'name'], 'verbose_name': 'Stock', 'verbose_name_plural': 'Stock'},
        ),
    ]