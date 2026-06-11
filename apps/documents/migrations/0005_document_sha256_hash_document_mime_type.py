# Generated manually on 2026-06-10
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('documents', '0004_timbrefiscal_generatedcertificate'),
    ]

    operations = [
        migrations.AddField(
            model_name='document',
            name='sha256_hash',
            field=models.CharField(
                blank=True,
                default='',
                db_index=True,
                max_length=64,
                verbose_name='Hash SHA-256',
            ),
        ),
        migrations.AddField(
            model_name='document',
            name='mime_type',
            field=models.CharField(
                blank=True,
                default='',
                max_length=100,
                verbose_name='Type MIME',
            ),
        ),
    ]
