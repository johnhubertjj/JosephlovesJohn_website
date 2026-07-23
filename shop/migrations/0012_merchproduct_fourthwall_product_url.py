from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("shop", "0011_update_buddlea_sweatshirt_mockups"),
    ]

    operations = [
        migrations.AddField(
            model_name="merchproduct",
            name="fourthwall_product_url",
            field=models.URLField(
                blank=True,
                help_text=(
                    "Public Fourthwall product URL. When set, the merch page sends customers "
                    "to Fourthwall to choose a size and complete checkout."
                ),
            ),
        ),
    ]
