from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("fpl_data", "0005_player_transfers_in_event"),
    ]

    operations = [
        migrations.AddField(
            model_name="fixture",
            name="finished_provisional",
            field=models.BooleanField(default=False),
        ),
    ]
