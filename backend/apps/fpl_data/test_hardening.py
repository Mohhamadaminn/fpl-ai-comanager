"""Tests for: level scores in the comparison, input limits, the global LLM budget, single-flight squad
fetching and the shared model inputs. None of these need a database."""
import json
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient

from . import expected_points as xp
from . import llm, squad_insights
from .compare_engine import ASPECT_WORDS, _fallback_verdict, _pick_winner, _scores_tied


def _entry(pid, name, score, multiplier=1.0):
    return {"id": pid, "name": name, "score": score, "availability": {"multiplier": multiplier}}


class ScoreTieTests(SimpleTestCase):
    def test_scores_that_show_the_same_number_are_a_tie(self):
        self.assertTrue(_scores_tied(46.0, 46.0))
        self.assertTrue(_scores_tied(45.5, 46.4))   # the page shows 46 and 46 (halves round up, like Math.round)
        self.assertTrue(_scores_tied(45.6, 46.4))

    def test_scores_that_show_different_numbers_are_not(self):
        self.assertFalse(_scores_tied(45.4, 46.4))   # 45 vs 46
        self.assertFalse(_scores_tied(46.4, 46.5))   # 46 vs 47
        self.assertFalse(_scores_tied(30, 60))

    def test_a_tie_has_no_caution_when_both_are_fully_available(self):
        _, override, caution = _pick_winner(_entry(1, "A", 46.0), _entry(2, "B", 46.0), tie=True)
        self.assertFalse(override)
        self.assertIsNone(caution)

    def test_a_tie_names_every_doubtful_player_instead_of_blaming_the_reference_side(self):
        _, _, caution = _pick_winner(_entry(1, "A", 46.0), _entry(2, "B", 46.0, 0.5), tie=True)
        self.assertIn("B is doubtful", caution)
        self.assertNotIn("higher score", caution)

    def test_a_ruled_out_player_still_loses_a_tie(self):
        winner_id, override, _ = _pick_winner(_entry(1, "A", 46.0, 0), _entry(2, "B", 46.0), tie=True)
        self.assertEqual(winner_id, 2)
        self.assertTrue(override)

    def test_fallback_sentence_for_a_tie_picks_nobody(self):
        facts = {
            "edges": [{"aspect": "form", "ahead": "winner"}],
            "keeps_it_close": {"aspect": "fixtures_fdr", "ahead": "other"},
        }
        a, b = _entry(1, "A", 46.0), _entry(2, "B", 46.0)
        text = _fallback_verdict(a, b, facts, "en", True, False, False, tie=True)
        self.assertIn("score the same overall", text)
        self.assertIn("no clear pick", text)
        self.assertIn(f"{{player_1}} is ahead on {ASPECT_WORDS['en']['form']}", text)
        self.assertIn(f"{{player_2}} is ahead on {ASPECT_WORDS['en']['fixtures_fdr']}", text)
        self.assertNotIn("better pick", text)
        self.assertNotIn("slightly", text)
        fa = _fallback_verdict(a, b, facts, "fa", True, False, False, tie=True)
        self.assertIn("امتیاز یکسانی", fa)


class ParseTeamIdTests(SimpleTestCase):
    def test_plain_ids_and_links(self):
        self.assertEqual(squad_insights.parse_team_id("989051"), 989051)
        self.assertEqual(squad_insights.parse_team_id(" 989051 "), 989051)
        self.assertEqual(
            squad_insights.parse_team_id("https://fantasy.premierleague.com/entry/989051/event/11"), 989051)

    def test_junk_is_rejected(self):
        for text in ("", None, "abc", "0", "-5", "1" * 30, "/entry/" + "9" * 30, "١٢٣٤٥", "12 34"):
            self.assertIsNone(squad_insights.parse_team_id(text), text)


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class PlayerListInputTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_bad_query_parameters_are_400_not_500(self):
        client = APIClient()
        for query in ("page=abc", "page=-1", "page=" + "9" * 40, "team=abc", "position=XYZ"):
            response = client.get(f"/api/players/?{query}")
            self.assertEqual(response.status_code, 400, query)


class _FakePipeline:
    def __init__(self, store):
        self.store, self.ops = store, []

    def exists(self, key):
        self.ops.append(lambda: int(key in self.store))

    def incr(self, key):
        def run():
            self.store[key] = self.store.get(key, 0) + 1
            return self.store[key]
        self.ops.append(run)

    def expire(self, key, seconds):
        self.ops.append(lambda: True)

    def execute(self):
        return [op() for op in self.ops]


class _FakeRedis:
    def __init__(self):
        self.store = {}

    def pipeline(self, transaction=False):
        return _FakePipeline(self.store)

    def set(self, key, value, ex=None):
        self.store[key] = value


@override_settings(LLM_GLOBAL_PER_MINUTE=3, LLM_GLOBAL_PER_DAY=100, LLM_COOLDOWN_SECONDS=30)
class LLMBudgetTests(SimpleTestCase):
    def setUp(self):
        self.redis = _FakeRedis()
        patcher = mock.patch.object(llm, "_redis", return_value=self.redis)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_calls_are_allowed_until_the_minute_budget_is_used_up(self):
        self.assertEqual([llm.llm_allowed() for _ in range(5)], [True, True, True, False, False])

    @override_settings(LLM_GLOBAL_PER_MINUTE=100, LLM_GLOBAL_PER_DAY=2)
    def test_the_daily_budget_is_enforced_too(self):
        self.assertEqual([llm.llm_allowed() for _ in range(4)], [True, True, False, False])

    def test_a_recorded_failure_pauses_every_call(self):
        self.assertTrue(llm.llm_allowed())
        llm.llm_record_failure()
        self.assertFalse(llm.llm_allowed())

    def test_no_redis_means_no_llm_spending(self):
        with mock.patch.object(llm, "_redis", side_effect=ConnectionError("down")):
            self.assertFalse(llm.llm_allowed())

    def test_only_service_trouble_counts_as_an_outage(self):
        import httpx
        from groq import APIConnectionError, APIStatusError

        request = httpx.Request("POST", "https://api.groq.com/x")
        self.assertTrue(llm.is_llm_outage(APIConnectionError(request=request)))
        for code, expected in ((429, True), (503, True), (400, False), (404, False)):
            error = APIStatusError("x", response=httpx.Response(code, request=request), body=None)
            self.assertEqual(llm.is_llm_outage(error), expected, code)
        self.assertFalse(llm.is_llm_outage(ValueError("bad json")))


class SingleFlightSquadTests(SimpleTestCase):
    def test_a_request_that_waited_for_the_lock_reads_the_cache_instead_of_calling_fpl(self):
        payload = json.dumps({"slots": {"1": 1}, "picks_gw": "Gameweek 11", "pending": 0, "bank": 5})
        fake = mock.MagicMock()
        fake.get.side_effect = [None, payload]        # miss before the lock, hit after it
        fake.lock.return_value.acquire.return_value = True
        target = mock.Mock(fpl_id=12)
        with mock.patch.object(squad_insights, "redis_client", fake), \
                mock.patch.object(squad_insights, "_fetch_and_cache_squad") as fetch:
            result = squad_insights._load_squad(123, target)
        fetch.assert_not_called()
        self.assertEqual(result, ({1: 1}, "Gameweek 11", 0, 5))
        fake.lock.return_value.release.assert_called_once()

    def test_without_redis_the_request_still_fetches(self):
        fake = mock.MagicMock()
        fake.get.return_value = None
        fake.lock.side_effect = ConnectionError("down")
        with mock.patch.object(squad_insights, "redis_client", fake), \
                mock.patch.object(squad_insights, "_fetch_and_cache_squad", return_value="fetched") as fetch:
            self.assertEqual(squad_insights._load_squad(123, mock.Mock(fpl_id=12)), "fetched")
        fetch.assert_called_once()


class SharedBundleTests(SimpleTestCase):
    def setUp(self):
        xp.clear_bundle()
        self.addCleanup(xp.clear_bundle)
        players = mock.MagicMock()
        players.objects.filter.return_value.values_list.return_value = []
        for patcher in (
            mock.patch.object(xp, "Player", players),
            mock.patch.object(xp, "load_dataset", return_value=mock.Mock(rows={})),
            mock.patch.object(xp, "prepare", return_value=object()),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_inputs_are_built_once_while_the_data_is_unchanged(self):
        with mock.patch.object(xp, "_data_version", return_value=(12, 100, 500, 40)):
            first = xp.get_bundle(12)
            second = xp.get_bundle(12)
        self.assertIs(first, second)
        self.assertEqual(xp.load_dataset.call_count, 1)
        self.assertEqual(xp.prepare.call_count, 1)

    def test_new_data_rebuilds_them(self):
        with mock.patch.object(xp, "_data_version", return_value=(12, 100, 500, 40)):
            xp.get_bundle(12)
        with mock.patch.object(xp, "_data_version", return_value=(12, 101, 501, 40)):
            xp.get_bundle(12)
        self.assertEqual(xp.load_dataset.call_count, 2)

    def test_they_expire(self):
        with mock.patch.object(xp, "_data_version", return_value=(12, 100, 500, 40)):
            first = xp.get_bundle(12)
            first.built_at -= xp.BUNDLE_TTL + 1
            self.assertIsNot(xp.get_bundle(12), first)
