from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("fpl_data", "0004_team_code"),
    ]

    operations = [
        migrations.AddField(
            model_name="player",
            name="transfers_in_event",
            field=models.PositiveIntegerField(default=0),
        ),
    ]
