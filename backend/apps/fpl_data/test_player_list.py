from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.fpl_data.models import Player, Team


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class PlayerListOrderTests(TestCase):
    def setUp(self):
        cache.clear()
        self.team = Team.objects.create(fpl_id=1, name="Arsenal", short_name="ARS")
        other = Team.objects.create(fpl_id=2, name="Chelsea", short_name="CHE")
        # created in a mixed order; points are highest for the forward, so a plain points sort would put him first
        for fpl_id, name, position, points, team in [
            (1, "Fwd", "FWD", 200, self.team), (2, "Mid", "MID", 150, self.team), (3, "Gk", "GKP", 60, self.team),
            (4, "Def", "DEF", 90, self.team), (5, "Def2", "DEF", 120, self.team), (6, "Other", "MID", 300, other),
        ]:
            Player.objects.create(fpl_id=fpl_id, first_name=name, second_name=name, web_name=name, team=team,
                                  position=position, price=5.0, total_points=points)

    def names(self, **params):
        response = APIClient().get("/api/players/", params)
        self.assertEqual(response.status_code, 200)
        return [p["web_name"] for p in response.json()["results"]]

    def test_a_whole_team_is_grouped_by_position_and_sorted_inside_each(self):
        team_id = Team.objects.get(fpl_id=1).id
        self.assertEqual(self.names(team=team_id), ["Gk", "Def2", "Def", "Mid", "Fwd"])

    def test_other_requests_keep_the_plain_sort(self):
        self.assertEqual(self.names()[0], "Other")                       # highest points overall
        team_id = Team.objects.get(fpl_id=1).id
        self.assertEqual(self.names(team=team_id, position="DEF"), ["Def2", "Def"])
