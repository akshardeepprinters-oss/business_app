# Generated manually for stock usage and usage templates

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('jobs', '0008_remove_deletedjob_original_id'),
        ('management', '0006_alter_stock_paper_type'),
    ]

    operations = [
        migrations.CreateModel(
            name='StockUsage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('quantity_used', models.DecimalField(decimal_places=2, help_text='Quantity used from stock', max_digits=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('job', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='stock_usages', to='jobs.job')),
                ('stock', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='usages', to='management.stock')),
            ],
            options={
                'verbose_name': 'Stock Usage',
                'verbose_name_plural': 'Stock Usages',
            },
        ),
        migrations.CreateModel(
            name='UsageTemplate',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(help_text='Template name', max_length=255)),
                ('material_type', models.CharField(choices=[('ink', 'Ink'), ('chemicals', 'Chemicals')], help_text='Type of material', max_length=20)),
                ('base_quantity', models.DecimalField(decimal_places=2, default=0, help_text='Base quantity per job', max_digits=10)),
                ('per_sheet_quantity', models.DecimalField(decimal_places=4, default=0, help_text='Additional quantity per sheet', max_digits=10)),
                ('per_color_multiplier', models.DecimalField(decimal_places=2, default=1, help_text='Multiplier for color jobs', max_digits=5)),
                ('min_job_size', models.CharField(blank=True, help_text='Minimum job size this applies to', max_length=100)),
                ('max_job_size', models.CharField(blank=True, help_text='Maximum job size this applies to', max_length=100)),
                ('is_active', models.BooleanField(default=True, help_text='Whether this template is active')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('stock', models.ForeignKey(help_text='Stock item this template applies to', on_delete=django.db.models.deletion.CASCADE, to='management.stock')),
            ],
            options={
                'verbose_name': 'Usage Template',
                'verbose_name_plural': 'Usage Templates',
            },
        ),
    ]