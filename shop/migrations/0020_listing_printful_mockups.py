from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('shop', '0019_listing_versions'),
    ]

    operations = [
        migrations.AddField(
            model_name='listing',
            name='printful_mockups',
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
