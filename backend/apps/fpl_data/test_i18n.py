"""English / Persian wording of the website API: catalog health, fallbacks, and that the language only
changes text (never a decision or a number)."""
import re
from string import Formatter
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient
from rest_framework.throttling import SimpleRateThrottle

from apps.fpl_data import compare_engine as ce
from apps.fpl_data import expected_points as xp
from apps.fpl_data import squad_insights as si
from apps.fpl_data.i18n import LocalizedError, error_message, join_and, tr, tr_plural
from apps.fpl_data.test_squad_tiers import ev
from apps.fpl_data.web_text import MESSAGES

PERSIAN_LETTER = re.compile(r"[؀-ۿ]")
NON_LATIN_DIGIT = re.compile(r"[۰-۹٠-٩]")


def fields(text):
    return {name for _, name, _, _ in Formatter().parse(text) if name}


class CatalogTests(SimpleTestCase):
    def test_every_entry_has_both_languages(self):
        for key, entry in MESSAGES.items():
            self.assertEqual(set(entry), {"en", "fa"}, key)
            self.assertTrue(entry["en"].strip() and entry["fa"].strip(), key)

    def test_placeholders_match_between_languages(self):
        for key, entry in MESSAGES.items():
            self.assertEqual(fields(entry["en"]), fields(entry["fa"]), key)

    def test_persian_text_is_persian_and_uses_latin_digits(self):
        for key, entry in MESSAGES.items():
            self.assertIsNone(NON_LATIN_DIGIT.search(entry["fa"]), f"{key}: use Latin digits")
            if key != "label_xgi_recent":   # "xGI اخیر" still has Persian letters; guard against pasted English
                self.assertTrue(PERSIAN_LETTER.search(entry["fa"]), key)

    def test_english_catalog_matches_the_original_constants(self):
        for key, spec in ce.METRICS.items():
            self.assertEqual(tr(f"label_{key}"), spec["label"])
        for key, text in ce.FIELD_DESCRIPTIONS.items():
            self.assertEqual(tr(f"desc_{key}"), text)
        for key, label in si.TIER_LABELS.items():
            self.assertEqual(tr(f"tier_{key}"), label)
        for key, title in si.TITLES.items():
            self.assertEqual(tr(f"title_{key}"), title)
        for status, word in ce.STATUS_LABELS.items():
            self.assertEqual(tr(f"status_{status}"), word)

    def test_every_breakdown_axis_has_a_label_and_description(self):
        keys = {k for weights in ce.POSITION_WEIGHTS.values() for k in weights} | {"dc_recent", "minutes_per_game"}
        for key in keys:
            self.assertIn(f"label_{key}", MESSAGES)
            self.assertIn(f"desc_{key}", MESSAGES)


class LookupTests(SimpleTestCase):
    def test_unknown_language_falls_back_to_english(self):
        self.assertEqual(tr("err_no_gameweek", "de"), "No active gameweek found.")
        self.assertEqual(tr("err_no_gameweek", None), "No active gameweek found.")

    def test_persian_lookup_and_parameters(self):
        self.assertIn("1 تا 5", tr("err_horizon", "fa", max=5))
        self.assertEqual(tr("err_horizon", "en", max=5), "Choose between 1 and 5 gameweeks to look ahead.")

    def test_plural_picks_one_or_other_in_english_only(self):
        self.assertEqual(tr_plural("pts_recent", 1, "en", points=5), "5 pts in last game")
        self.assertEqual(tr_plural("pts_recent", 5, "en", points=31), "31 pts in last 5 games")
        self.assertEqual(tr_plural("pts_recent", 5, "fa", points=31), "31 امتیاز در 5 بازی اخیر")

    def test_join_and(self):
        self.assertEqual(join_and(["A", "B"], "en"), "A and B")
        self.assertEqual(join_and(["A", "B"], "fa"), "A و B")


class ErrorTests(SimpleTestCase):
    def test_str_stays_english_so_existing_handlers_do_not_change(self):
        error = LocalizedError("err_horizon", max=5)
        self.assertIsInstance(error, ValueError)
        self.assertEqual(str(error), "Choose between 1 and 5 gameweeks to look ahead.")

    def test_error_message_follows_the_language(self):
        error = LocalizedError("err_team_not_found")
        self.assertEqual(error_message(error, "en"), "Team not found. Check the link or ID.")
        self.assertTrue(PERSIAN_LETTER.search(error_message(error, "fa")))

    def test_plain_value_errors_pass_through(self):
        self.assertEqual(error_message(ValueError("boom"), "fa"), "boom")


def _stats(**overrides):
    base = {"last_apps": 5, "recent_apps": 5, "last_played_gw": 8, "season_minutes": 900}
    base.update(overrides)
    return base


class CompareWordingTests(SimpleTestCase):
    def player(self, status="a", news=""):
        return mock.Mock(status=status, news=news)

    def test_notes_exist_in_both_languages_with_the_same_type_and_level(self):
        cases = [
            ({"multiplier": 0}, _stats(), None),
            ({"multiplier": 0.5}, _stats(), None),
            ({"multiplier": 1}, _stats(last_apps=0), None),
            ({"multiplier": 1}, _stats(recent_apps=0), None),
            ({"multiplier": 1}, _stats(), {"missed": 4, "games_since": 1}),
            ({"multiplier": 1}, _stats(), {"missed": 4, "games_since": 2}),
            ({"multiplier": 1}, _stats(recent_apps=2), None),
            ({"multiplier": 1}, _stats(season_minutes=10), None),
        ]
        for availability, stats, returned in cases:
            args = (self.player("i", "Knee"), availability, stats, [5, 6, 7, 8, 9], 80.0, returned)
            en = ce._player_notes(*args, lang="en")
            fa = ce._player_notes(*args, lang="fa")
            self.assertEqual([(n["type"], n["level"]) for n in en], [(n["type"], n["level"]) for n in fa])
            self.assertTrue(en)
            for note in fa:
                self.assertTrue(PERSIAN_LETTER.search(note["text"]), note)
                self.assertNotIn("{", note["text"])

    def test_default_language_is_unchanged(self):
        notes = ce._player_notes(self.player("i", "Knee."), {"multiplier": 0}, _stats(), [5, 6, 7, 8, 9], 80.0)
        self.assertEqual(
            notes[0]["text"],
            "Ruled out for the next gameweek (injured), so he is not recommended as a pick. News: Knee."
            " His score only shows how well he plays when fit.",
        )

    def test_cautions_keep_the_same_winner_in_both_languages(self):
        def entry(i, name, score, mult=1.0):
            return {"id": i, "name": name, "score": score, "availability": {"multiplier": mult}}

        for a, b in [(entry(1, "A", 50, 0), entry(2, "B", 40)), (entry(1, "A", 50, 0), entry(2, "B", 40, 0)),
                     (entry(1, "A", 50, 0.5), entry(2, "B", 40))]:
            en = ce._pick_winner(a, b, False, "en")
            fa = ce._pick_winner(a, b, False, "fa")
            self.assertEqual(en[:2], fa[:2])
            self.assertTrue(PERSIAN_LETTER.search(fa[2]))
        both = ce._pick_winner(entry(1, "A", 46, 0.5), entry(2, "B", 46, 0.5), True, "fa")[2]
        self.assertIn("A و B", both)


class SquadInsightWordingTests(SimpleTestCase):
    CASES = [("another_chance", "mild", "FWD"), ("another_chance", "mild", "DEF"),
             ("another_chance", "underperforming", "MID"), ("another_chance", "underperforming", "GKP"),
             ("move_on", "watch", "MID"), ("move_on", "unavailable", "MID"), ("move_on", "minutes", "MID"),
             ("move_on", "slump", "MID"), ("move_on", "outlook", "DEF")]

    def make(self, position):
        e = ev("Name", position=position, underlying=30, actual=60, engine_score=40, fixture_score=20)
        e["fixture"]["fixtures"] = [{"opponent": "ARS", "home": True}, {"opponent": "CHE", "home": False}]
        e["engine"]["breakdown"]["team_strength"] = {"score": 20, "weight": 0.2}
        return e

    def test_persian_templates_fill_completely_and_keep_every_number(self):
        for title, kind, position in self.CASES:
            e = self.make(position)
            en = si._template_reason(title, kind, e, 5, "en")
            fa = si._template_reason(title, kind, e, 5, "fa")
            self.assertTrue(PERSIAN_LETTER.search(fa), (title, kind))
            self.assertNotRegex(re.sub(r"\{player_\d+\}", "", fa), r"[{}]")
            self.assertIn("{player_", fa)    # placeholder survives for the later name substitution
            # the LLM rewrite guard compares numbers, so the Persian base must carry exactly the same ones
            self.assertEqual(si._numbers(en), si._numbers(fa), (title, kind, position))

    def test_english_wording_is_unchanged(self):
        text = si._template_reason("another_chance", "underperforming", ev("Att", position="MID"), 5)
        self.assertIn("likely to follow", text)
        self.assertEqual(si._format_fixtures([{"opponent": "ARS", "home": True}, {"opponent": "CHE", "home": False}]),
                         "ARS home, CHE away")

    def test_fixture_list_in_persian(self):
        text = si._format_fixtures([{"opponent": "ARS", "home": True}, {"opponent": "CHE", "home": False}], "fa")
        self.assertEqual(text, "ARS خانگی، CHE خارج از خانه")

    def test_percentile_bands_do_not_depend_on_language(self):
        for pct in (10, 40, 50, 60, 90):
            self.assertEqual(
                [bool(si._percentile_phrase(pct, "x", lang)) for lang in ("en", "fa")], [True, True])
        self.assertNotEqual(si._percentile_phrase(80, "x", "en"), si._percentile_phrase(20, "x", "en"))
        self.assertNotEqual(si._percentile_phrase(80, "x", "fa"), si._percentile_phrase(20, "x", "fa"))


class ExpectedPointsWordingTests(SimpleTestCase):
    def entry(self, **kw):
        base = {"status": "a", "chance_of_playing_next_round": None, "p_play": 0.95,
                "fixtures": [{"opponent": "BOU", "home": True, "fdr": 2}], "news": ""}
        base.update(kw)
        return base

    def test_language_never_changes_the_decision(self):
        cases = [
            (self.entry(status="i", news="Knee"), 80, None, 90),
            (self.entry(status="d"), 80, None, 90),
            (self.entry(fixtures=[]), 80, None, 90),
            (self.entry(p_play=0.2), 80, None, 90),
            (self.entry(p_play=0.5), 80, None, 90),
            (self.entry(), 75, None, 80), (self.entry(), 75, None, 58), (self.entry(), 40, None, 30),
            (self.entry(), 80, "slump", 90), (self.entry(), 80, "minutes", 90), (self.entry(), None, None, None),
            (self.entry(fixtures=[{"opponent": "A", "home": True, "fdr": 2}] * 2), 80, None, 90),
        ]
        for args in cases:
            en = xp.player_verdict(*args, lang="en")
            fa = xp.player_verdict(*args, lang="fa")
            self.assertEqual(en["tone"], fa["tone"])
            self.assertTrue(fa["label"] and fa["note"])
            if not args[0].get("news"):
                self.assertTrue(PERSIAN_LETTER.search(fa["label"]) and PERSIAN_LETTER.search(fa["note"]), args)

    def test_player_news_is_passed_through_untranslated(self):
        verdict = xp.player_verdict(self.entry(status="i", news="Knee injury - 75% chance"), 99, lang="fa")
        self.assertEqual(verdict["note"], "Knee injury - 75% chance")

    def test_captain_reasons(self):
        captain = {"fixtures": [{"opponent": "CHE", "home": False, "fdr": 2}, {"opponent": "LIV", "home": True, "fdr": 3}],
                   "premium": False, "p_play": 0.5}
        self.assertEqual(xp.captain_reasons(captain, [], "en"), ["Double gameweek", "Away at CHE", "Home vs LIV"])
        fa = xp.captain_reasons(captain, [], "fa")
        self.assertEqual(len(fa), 3)
        self.assertIn("CHE", fa[1])


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class EndpointLanguageTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        rates = mock.patch.dict(SimpleRateThrottle.THROTTLE_RATES, {"llm_burst": "50/min", "llm_daily": "500/day"})
        rates.start()
        self.addCleanup(rates.stop)
        self.client = APIClient()

    def post(self, url, body):
        return self.client.post(url, body, format="json", HTTP_X_FORWARDED_FOR="203.0.113.7")

    def test_squad_xp_passes_the_language_and_defaults_to_english(self):
        with mock.patch("apps.fpl_data.views.get_squad_expected_points", return_value={"ok": True}) as fn:
            self.post("/api/squad-xp/", {"team": "1", "lang": "fa"})
            self.post("/api/squad-xp/", {"team": "1"})
        self.assertEqual([c.args for c in fn.call_args_list], [("1", "fa"), ("1", "en")])

    def test_unknown_language_is_rejected(self):
        self.assertEqual(self.post("/api/squad-xp/", {"team": "1", "lang": "de"}).status_code, 400)

    def test_error_text_follows_the_request_language(self):
        error = LocalizedError("err_team_not_found")
        for url, target, body in [
            ("/api/squad-xp/", "get_squad_expected_points", {"team": "1"}),
            ("/api/squad-insights/", "get_squad_insights", {"team": "1"}),
            ("/api/compare-players/", "compare_players", {"player_a_id": 1, "player_b_id": 2}),
        ]:
            with mock.patch(f"apps.fpl_data.views.{target}", side_effect=error):
                en = self.post(url, body).json()
                fa = self.post(url, {**body, "lang": "fa"}).json()
            self.assertEqual(en, {"error": "Team not found. Check the link or ID."}, url)
            self.assertEqual(fa, {"error": tr("err_team_not_found", "fa")}, url)


class VerdictTextRulesTests(SimpleTestCase):
    """The comparison verdict must be clean, fluent text: no internal codes, no stray English in Persian."""

    def _entries(self):
        def entry(score):
            return {"breakdown": {"form": {"weight": 0.5, "score": score}}, "playing_factor": 1.0, "base_score": 50.0}
        return entry(80), entry(40)

    def test_codes_are_rejected_even_when_the_underscore_was_dropped(self):
        from apps.fpl_data.compare_engine import _verdict_clean
        for bad in ("{player_1} leads (xgi_recent).", "{player_1} leads (xgirecent).", "teamstrength matters", "the winner is ahead"):
            self.assertFalse(_verdict_clean(bad, "en"), bad)
        self.assertTrue(_verdict_clean("{player_1} is ahead on recent form.", "en"))

    def test_persian_verdict_must_be_persian(self):
        from apps.fpl_data.compare_engine import _verdict_clean
        self.assertTrue(_verdict_clean("{player_1} در فرم اخیر از {player_2} جلوتر است و در FPL انتخاب بهتری است.", "fa"))
        self.assertFalse(_verdict_clean("{player_1} در xGI اخیر جلوتر است.", "fa"))
        self.assertFalse(_verdict_clean("{player_1} در team strength جلوتر است.", "fa"))

    def test_edges_describe_aspects_in_the_answer_language(self):
        from apps.fpl_data.compare_engine import ASPECT_WORDS, _verdict_edges
        winner, other = self._entries()
        # "form" is the only axis here; its meaning is handed to the LLM in the language of the answer
        self.assertEqual(_verdict_edges(winner, other, "fa")["edges"][0]["meaning"], ASPECT_WORDS["fa"]["form"])
        self.assertEqual(_verdict_edges(winner, other)["edges"][0]["meaning"], ASPECT_WORDS["en"]["form"])

    def test_persian_fallback_is_written_not_colloquial(self):
        from apps.fpl_data.compare_engine import _fallback_verdict, _verdict_edges
        winner, other = self._entries()
        winner["id"], other["id"] = 1, 2
        facts = _verdict_edges(winner, other, "fa")
        text = _fallback_verdict(winner, other, facts, "fa", False, False, False)
        self.assertIn("انتخاب بهتری است", text)
        self.assertNotRegex(text, r"(جلوتره|بهتریه|نزدیکه)")

    def test_out_of_ten_text(self):
        self.assertEqual(tr("out_of_10", "en", n=7), "7 / 10")
        self.assertEqual(tr("out_of_10", "fa", n=7), "7 از 10")


class VerdictQualityTests(SimpleTestCase):
    """Numbers in the verdict must come from the data, level aspects must stay unmentioned, and the
    paragraphs of a verdict must have labels in both languages."""

    ALLOWED = {31.0, 25.0, 5.0, 10.0, 90.0, 1.09, 0.06, 6.0, 16.0}

    def test_numbers_must_be_given_numbers(self):
        from apps.fpl_data.compare_engine import _numbers_ok
        self.assertTrue(_numbers_ok("{player_12} has 31 points in his last 5 games to 25.", self.ALLOWED))
        self.assertTrue(_numbers_ok("{player_12} concedes 1.1 xGC per 90.", self.ALLOWED))   # rounded to one decimal
        self.assertTrue(_numbers_ok("{player_12} در 5 بازی اخیر ۳۱ امتیاز گرفته.", self.ALLOWED))  # Persian digits read as Latin
        self.assertFalse(_numbers_ok("{player_12} has 33 points in his last 5 games.", self.ALLOWED))
        self.assertFalse(_numbers_ok("{player_12} concedes 0.8 per 90.", self.ALLOWED))

    def test_player_ids_in_placeholders_are_not_numbers(self):
        from apps.fpl_data.compare_engine import _numbers_ok
        self.assertTrue(_numbers_ok("{player_98765} is ahead of {player_43210}.", set()))

    def test_level_playing_time_is_caught_in_persian_too(self):
        from apps.fpl_data.compare_engine import _PLAYING_TIME_RE
        self.assertTrue(_PLAYING_TIME_RE.search("هر دو به طور مساوی زمان بازی می‌کنند."))
        self.assertTrue(_PLAYING_TIME_RE.search("both are regular starters"))
        self.assertFalse(_PLAYING_TIME_RE.search("{player_1} در فرم اخیر جلوتر است."))

    def test_defensive_actions_become_an_edge_only_with_a_real_threat(self):
        from apps.fpl_data.compare_engine import _verdict_edges

        def entry(bonus, active):
            return {"breakdown": {"dc_recent": {"weight": 0, "score": 50, "bonus": bonus, "active": active}},
                    "playing_factor": 1.0, "base_score": 50.0}
        facts = _verdict_edges(entry(4.0, True), entry(1.0, True))
        self.assertEqual(facts["truth"]["dc_recent"], "winner")
        facts = _verdict_edges(entry(0.0, False), entry(0.0, False))
        self.assertNotIn("dc_recent", facts["truth"])

    def test_verdict_parts_have_labels_in_both_languages(self):
        from apps.fpl_data.compare_engine import _parts_text, _verdict_parts
        fields = {"pick": "A.", "other_side": "", "bottom_line": "B."}
        for lang in ("en", "fa"):
            parts = _verdict_parts(fields, lang, False)
            self.assertEqual([p["key"] for p in parts], ["pick", "bottom_line"])   # the empty field is dropped
            self.assertTrue(all(p["label"] for p in parts))
            self.assertEqual(_parts_text(parts), "A. B.")
        self.assertEqual(_verdict_parts(fields, "en", True)[0]["label"], "Summary")
