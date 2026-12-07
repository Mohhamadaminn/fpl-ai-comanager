from django.db import models


class Team(models.Model):
    """A Premier League club, e.g. Arsenal, Liverpool."""
    fpl_id = models.PositiveIntegerField(unique=True)  # 'id' from FPL API
    name = models.CharField(max_length=100)
    short_name = models.CharField(max_length=10)
    code = models.PositiveIntegerField(null=True, blank=True)  # 'code' from FPL API; used for the club badge

    strength_overall_home = models.PositiveSmallIntegerField(null=True, blank=True)
    strength_overall_away = models.PositiveSmallIntegerField(null=True, blank=True)
    strength_attack_home = models.PositiveSmallIntegerField(null=True, blank=True)
    strength_attack_away = models.PositiveSmallIntegerField(null=True, blank=True)
    strength_defence_home = models.PositiveSmallIntegerField(null=True, blank=True)
    strength_defence_away = models.PositiveSmallIntegerField(null=True, blank=True)

    def __str__(self):
        return self.name


class Player(models.Model):
    class Position(models.TextChoices):
        GOALKEEPER = "GKP", "Goalkeeper"
        DEFENDER = "DEF", "Defender"
        MIDFIELDER = "MID", "Midfielder"
        FORWARD = "FWD", "Forward"

    fpl_id = models.PositiveIntegerField(unique=True)  # 'id' from FPL API
    code = models.PositiveIntegerField(null=True, blank=True)  # 'code' from FPL API, used for the official photo URL
    first_name = models.CharField(max_length=100)
    second_name = models.CharField(max_length=100)
    web_name = models.CharField(max_length=100)  # display name, e.g. "Salah"
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="players")
    position = models.CharField(max_length=3, choices=Position.choices)

    price = models.DecimalField(max_digits=4, decimal_places=1)  # now_cost / 10
    form = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    total_points = models.IntegerField(default=0)
    selected_by_percent = models.DecimalField(max_digits=5, decimal_places=1, default=0)
    # Transfers in during the current gameweek ('transfers_in_event'): a "popular right now" signal used to rank
    # Squad Check replacements. 0 until the next bootstrap sync fills it.
    transfers_in_event = models.PositiveIntegerField(default=0)

    # Season-to-date underlying stats (from bootstrap-static)
    expected_goals = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    expected_assists = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    expected_goal_involvements = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    ict_index = models.DecimalField(max_digits=6, decimal_places=1, default=0)
    expected_goals_conceded = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    clearances_blocks_interceptions = models.PositiveIntegerField(default=0)
    recoveries = models.PositiveIntegerField(default=0)
    tackles = models.PositiveIntegerField(default=0)
    defensive_contribution = models.PositiveIntegerField(default=0)
    defensive_contribution_per_90 = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    status = models.CharField(max_length=1, default="a")  # a=available, i=injured, d=doubtful, s=suspended, u=unavailable
    news = models.CharField(max_length=255, blank=True, default="")
    chance_of_playing_next_round = models.PositiveSmallIntegerField(null=True, blank=True)

    # FPL's own expected points for the next gameweek ('ep_next' in bootstrap-static). Kept only as a
    # reference to sanity-check our own expected-points model against; the model never uses it.
    official_ep_next = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.web_name


class Gameweek(models.Model):
    fpl_id = models.PositiveIntegerField(unique=True)  # 'id' / event number
    name = models.CharField(max_length=50)  # "Gameweek 1"
    deadline_time = models.DateTimeField()
    is_current = models.BooleanField(default=False)
    is_next = models.BooleanField(default=False)
    finished = models.BooleanField(default=False)
    average_entry_score = models.PositiveIntegerField(null=True, blank=True)
    highest_score = models.PositiveIntegerField(null=True, blank=True)
    reminder_sent = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class Fixture(models.Model):
    """A single match between two teams, with per-side difficulty."""
    fpl_id = models.PositiveIntegerField(unique=True)  # 'id' from FPL API
    gameweek = models.ForeignKey(Gameweek, on_delete=models.CASCADE, related_name="fixtures", null=True, blank=True)
    team_home = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="home_fixtures")
    team_away = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="away_fixtures")

    difficulty_home = models.PositiveSmallIntegerField(null=True, blank=True)  # FDR for home team
    difficulty_away = models.PositiveSmallIntegerField(null=True, blank=True)  # FDR for away team
    kickoff_time = models.DateTimeField(null=True, blank=True)
    finished = models.BooleanField(default=False)
    # The match is over and bonus points are in, but FPL has not officially finalized it yet. FPL only
    # flips `finished` once the whole gameweek is checked (often a day later), so this is the signal
    # that the points are usable.
    finished_provisional = models.BooleanField(default=False)

    # Real final score ('team_h_score' / 'team_a_score' from the FPL fixtures endpoint); None until the
    # match is played or the fixtures are synced again. Includes own goals, unlike summing players' goals.
    team_home_score = models.PositiveSmallIntegerField(null=True, blank=True)
    team_away_score = models.PositiveSmallIntegerField(null=True, blank=True)

    def __str__(self):
        return f"{self.team_home.short_name} vs {self.team_away.short_name} (GW{self.gameweek_id})"


class PlayerGameweekStat(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="gameweek_stats")
    gameweek = models.ForeignKey(Gameweek, on_delete=models.CASCADE, related_name="player_stats")

    minutes = models.PositiveSmallIntegerField(default=0)
    goals_scored = models.PositiveSmallIntegerField(default=0)
    assists = models.PositiveSmallIntegerField(default=0)
    clean_sheets = models.PositiveSmallIntegerField(default=0)
    points = models.SmallIntegerField(default=0)

    expected_goals = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    expected_assists = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    expected_goal_involvements = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    bps = models.SmallIntegerField(default=0)
    ict_index = models.DecimalField(max_digits=6, decimal_places=1, default=0)
    clearances_blocks_interceptions = models.PositiveIntegerField(default=0)
    recoveries = models.PositiveIntegerField(default=0)
    tackles = models.PositiveIntegerField(default=0)
    defensive_contribution = models.PositiveIntegerField(default=0)
    expected_goals_conceded = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    # Inputs of the expected-points model. NULL = "not synced yet" (rows saved before these fields existed
    # stay NULL until the gameweek is synced again, e.g. with `backfill_live_stats`), which is different
    # from a real 0 and is left out of the model's rates instead of counting as zero.
    saves = models.PositiveSmallIntegerField(null=True, blank=True)
    bonus = models.PositiveSmallIntegerField(null=True, blank=True)
    yellow_cards = models.PositiveSmallIntegerField(null=True, blank=True)
    red_cards = models.PositiveSmallIntegerField(null=True, blank=True)

    is_final = models.BooleanField(default=False)  # True once the gameweek is officially finished
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("player", "gameweek")

    def __str__(self):
        return f"{self.player.web_name} - GW{self.gameweek.fpl_id}"