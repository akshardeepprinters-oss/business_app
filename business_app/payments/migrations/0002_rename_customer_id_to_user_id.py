# Generated manually to rename customer_id to user_id

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('payments', '0001_initial'),
    ]

    operations = [
        migrations.RenameField(
            model_name='payment',
            old_name='customer_id',
            new_name='user_id',
        ),
    ]