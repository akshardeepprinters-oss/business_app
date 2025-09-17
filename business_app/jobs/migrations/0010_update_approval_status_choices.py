# Generated migration to update approval status choices

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('jobs', '0009_job_is_fully_paid'),
    ]

    operations = [
        migrations.AlterField(
            model_name='job',
            name='approval_status',
            field=models.CharField(choices=[('Pending', 'Pending'), ('Approved', 'Approved')], default='Pending', max_length=20),
        ),
        migrations.AlterField(
            model_name='deletedjob',
            name='approval_status',
            field=models.CharField(default='Approved', max_length=20),
        ),
    ]