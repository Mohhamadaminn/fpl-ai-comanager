from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase

from apps.fpl_data import squad_insights as si


def ev(name="X", price=7.0, position="MID", mpg=80.0, underlying=40.0, actual=40.0, availability=1.0,
       engine_score=55.0, form_score=55.0, recent_ppg=4.0, earlier_ppg=4.0, games=5, fixture_score=50.0,
       earlier=True):
    """A hand-made evaluation with just the fields the classification reads."""
    player = SimpleNamespace(id=hash(name) % 10000, web_name=name, price=price, position=position, news="",
                             team=SimpleNamespace(short_name="TST"))
    return {
        "player": player,
        "totals": {"xgi": 2.0, "xgc": 3.0, "goals": 1, "assists": 1, "cs": 1, "points": 12},
        "mpg": mpg,
        "actual": actual,
        "underlying": underlying,
        "gap": round(underlying - actual, 1),
        "availability": {"multiplier": availability},
        "fixture": {"weighted_score": fixture_score, "next_score": 50.0, "fixtures": [], "hard": False},
        "engine": {
            "score": engine_score,
            "breakdown": {
                "form": {"score": form_score, "weight": 0.5, "games": games, "recent_points": int(recent_ppg * games),
                         "recent_points_per_game": recent_ppg},
                "fixtures_fdr": {"score": fixture_score, "weight": 0.2},
            },
        },
        "earlier": {"games": 6, "ppg": earlier_ppg} if earlier else None,
    }


def fine_player(name):
    """Average in every respect: no card at any tier."""
    return ev(name, underlying=45, actual=50, engine_score=55)


class ChanceTierTests(SimpleTestCase):
    def test_strict_player_is_a_strong_case(self):
        star = ev("Star", underlying=70, actual=30)              # gap 40
        chance, move_on = si._classify([star, fine_player("A")])
        self.assertEqual((chance[0], chance[1]), (star, "strong"))

    def test_medium_rules_find_a_smaller_gap(self):
        mid = ev("Mid", mpg=55, underlying=52, actual=38)        # gap 14: fails strict (gap 20 / mpg 60)
        self.assertFalse(si._is_chance(mid))
        self.assertTrue(si._is_chance(mid, "moderate"))
        chance, _ = si._classify([mid, fine_player("A")])
        self.assertEqual((chance[0], chance[1]), (mid, "moderate"))

    def test_strict_wins_over_medium_when_both_exist(self):
        strict, medium = ev("S", underlying=70, actual=30), ev("M", mpg=55, underlying=52, actual=38)
        self.assertEqual(si._classify([medium, strict])[0][0], strict)

    def test_default_level_is_the_original_strict_one(self):
        # the backtest calls _is_chance(ev) and must keep seeing the old rule
        self.assertFalse(si._is_chance(ev(mpg=55, underlying=52, actual=38)))


class MoveOnTierTests(SimpleTestCase):
    def test_deep_slump_is_strong(self):
        slump = ev("Slump", form_score=35, recent_ppg=1.5, earlier_ppg=5.0, engine_score=40)
        _, move_on = si._classify([slump, fine_player("A")])
        self.assertEqual((move_on[0], move_on[1], move_on[2]), (slump, "slump", "strong"))

    def test_mild_slump_is_moderate(self):
        # form 48 and a 0.7 drop: not a slump by the strict rule (<=45, >=1.0), but by the medium rule
        mild = ev("Mild", form_score=48, recent_ppg=3.3, earlier_ppg=4.0, engine_score=52)
        self.assertIsNone(si._slump_info(mild))
        self.assertIsNotNone(si._slump_info(mild, "moderate"))
        _, move_on = si._classify([mild, fine_player("A")])
        self.assertEqual((move_on[0], move_on[1], move_on[2]), (mild, "slump", "moderate"))

    def test_low_minutes_thresholds(self):
        fifty = ev("Fifty", mpg=50)
        self.assertIsNone(si._move_on_signal(fifty))                       # strict: under 45
        self.assertEqual(si._move_on_signal(fifty, "moderate")[1], "minutes")   # medium: under 55

    def test_outlook_threshold_is_looser_in_the_medium_tier(self):
        weak = ev("W", engine_score=48, form_score=60)
        self.assertIsNone(si._move_on_signal(weak))
        self.assertEqual(si._move_on_signal(weak, "moderate")[1], "outlook")

    def test_unavailable_player_is_always_a_strong_move_on(self):
        out = ev("Out", availability=0.0)
        _, move_on = si._classify([out, fine_player("A")])
        self.assertEqual((move_on[1], move_on[2]), ("unavailable", "strong"))

    def test_slump_default_level_is_strict_for_telegram_and_backtest(self):
        mild = ev("Mild", form_score=48, recent_ppg=3.3, earlier_ppg=4.0)
        self.assertIsNone(si._slump_info(mild))


class WeakFallbackTests(SimpleTestCase):
    def test_a_quiet_squad_gets_one_mild_move_on_card_for_the_worst_outlook(self):
        # nobody trips a strict or medium rule (all above the position average) but one is the weakest of the XI
        squad = [ev("A", engine_score=72), ev("B", engine_score=63), ev("Meh", engine_score=56, form_score=55)]
        chance, move_on = si._classify(squad)
        self.assertIsNone(chance)
        self.assertEqual((move_on[0]["player"].web_name, move_on[1], move_on[2]), ("Meh", "watch", "mild"))

    def test_a_genuinely_excellent_xi_gets_no_mild_move_on_card(self):
        squad = [ev("A", engine_score=80), ev("B", engine_score=70), ev("C", engine_score=66)]
        self.assertIsNone(si._weak_fallback(squad)[1])

    def test_otherwise_the_mild_card_is_the_biggest_gap(self):
        squad = [ev(n, engine_score=80, underlying=u, actual=a) for n, u, a in (("A", 40, 40), ("B", 48, 40), ("C", 45, 44))]
        chance, move_on = si._classify(squad)
        self.assertIsNone(move_on)
        self.assertEqual((chance[0]["player"].web_name, chance[1]), ("B", "mild"))

    def test_weak_tier_only_runs_when_nothing_else_was_found(self):
        star = ev("Star", underlying=70, actual=30)
        meh = ev("Meh", engine_score=47, form_score=60)       # would be a mild move-on, but strict chance exists
        chance, move_on = si._classify([star, meh])
        self.assertEqual(chance[1], "strong")
        self.assertEqual(move_on[2], "moderate")              # the medium tier finds him (outlook <= 50) instead

    def test_weak_fallback_never_flags_an_unavailable_or_doubtful_player(self):
        doubtful = ev("D", availability=0.5, engine_score=30)
        squad = [doubtful, ev("A", engine_score=70)]
        _, move_on = si._weak_fallback(squad)
        self.assertIsNone(move_on)

    def test_chance_fallback_needs_minutes_and_availability(self):
        benchwarmer = ev("Bench", mpg=10, underlying=48, actual=20, engine_score=80)
        hurt = ev("Hurt", availability=0.25, underlying=48, actual=20, engine_score=80)
        self.assertEqual(si._weak_fallback([benchwarmer, hurt]), (None, None))

    def test_nothing_to_show_for_an_empty_squad(self):
        self.assertEqual(si._classify([]), (None, None))


class MildWordingTests(SimpleTestCase):
    def test_mild_chance_text_is_soft_for_attack_and_defence(self):
        attack = ev("Att", position="FWD", underlying=48, actual=40)
        text = si._template_reason("another_chance", "mild", attack, 5)
        self.assertIn("small bounce back", text)
        self.assertNotIn("likely to follow", text)
        defence = ev("Def", position="DEF", underlying=48, actual=40)
        self.assertIn("small bounce back", si._template_reason("another_chance", "mild", defence, 5))

    def test_watch_text_is_honest_about_being_mild(self):
        text = si._template_reason("move_on", "watch", ev("Meh", engine_score=49), 5)
        self.assertIn("Nothing alarming yet", text)
        self.assertIn("keep an eye", text)
        self.assertNotIn("Consider a replacement", text)

    def test_strong_wording_is_unchanged(self):
        text = si._template_reason("another_chance", "underperforming", ev("Att", position="MID"), 5)
        self.assertIn("likely to follow", text)


def pool_entry(pid, price, score, team_id=None, reliable=True, mpa=80.0, playing_factor=1.0, transfers_in=0):
    return {
        "id": pid, "name": f"C{pid}", "team": "TST", "team_id": team_id or 100 + pid, "position": "MID",
        "price": price, "score": score, "code": None, "photo_url": None, "fixtures": [],
        "recent_points": 20, "games": 5, "reliable": reliable, "mpa": mpa, "playing_factor": playing_factor,
        "ownership": 10.0, "transfers_in": transfers_in,
    }


def outgoing(price=6.0, pid=1, team_id=1):
    return SimpleNamespace(id=pid, team_id=team_id, price=price, position="MID")


def names(options):
    return [o["name"] for o in options]


class ReplacementPickTests(SimpleTestCase):
    def pick(self, pool, out=None, out_score=55.0, squad=None, bank=0.0, kind="slump"):
        out = out or outgoing()
        return si._pick_replacements(out, out_score, squad or [out], pool, bank, kind=kind)

    def test_an_injured_player_is_replaced_by_any_decent_fit_player_whatever_his_old_score(self):
        # he scored 70 before getting hurt, but he produces nothing now: a 50 is an upgrade
        options = self.pick([pool_entry(2, 5.0, 50.0)], out_score=70.0, kind="unavailable")
        self.assertEqual(names(options), ["C2"])
        self.assertEqual(options[0]["tier"], "Top pick")

    def test_a_slumping_player_still_needs_a_clear_upgrade_for_a_top_pick(self):
        options = self.pick([pool_entry(2, 5.0, 58.0), pool_entry(3, 5.5, 66.0)], out_score=55.0)
        self.assertEqual(names(options), ["C3"])            # only the 66 clears 55 + 10
        self.assertEqual(options[0]["tier"], "Top pick")

    def test_without_a_clear_upgrade_a_solid_option_is_offered_instead_of_nothing(self):
        options = self.pick([pool_entry(2, 5.0, 58.0)], out_score=55.0)
        self.assertEqual(names(options), ["C2"])
        self.assertEqual(options[0]["tier"], "Solid option")

    def test_an_unreliable_player_is_a_backup_not_dropped(self):
        options = self.pick([pool_entry(2, 5.0, 60.0, reliable=False, mpa=50.0, playing_factor=0.7)])
        self.assertEqual((names(options), options[0]["tier"]), (["C2"], "Backup option"))

    def test_the_last_resort_still_returns_a_fit_player(self):
        options = self.pick([pool_entry(2, 5.0, 30.0, reliable=False, mpa=20.0, playing_factor=0.3)])
        self.assertEqual((names(options), options[0]["tier"]), (["C2"], "Backup option"))

    def test_a_cheaper_player_is_always_considered_and_shown(self):
        out = outgoing(price=6.0)
        pool = [pool_entry(2, 6.5, 80.0), pool_entry(3, 6.8, 79.0), pool_entry(4, 7.0, 78.0),
                pool_entry(5, 5.0, 62.0)]
        options = self.pick(pool, out=out, bank=1.0)
        self.assertIn("C5", names(options))
        self.assertEqual(len(options), 3)

    def test_only_pricier_players_pay_a_price_penalty(self):
        out = outgoing(price=6.0)
        pool = [pool_entry(2, 7.0, 60.0), pool_entry(3, 5.5, 59.0)]     # 60 - 1.5 = 58.5 < 59
        self.assertEqual(names(self.pick(pool, out=out, bank=1.0)), ["C3", "C2"])
        cheap_first = [pool_entry(2, 5.0, 60.0), pool_entry(3, 6.0, 60.5)]   # no penalty at the same price
        self.assertEqual(names(self.pick(cheap_first, out=out)), ["C3", "C2"])

    def test_the_price_ceiling_is_the_outgoing_price_plus_the_bank(self):
        pool = [pool_entry(2, 7.0, 70.0), pool_entry(3, 6.0, 60.0)]
        self.assertEqual(names(self.pick(pool, bank=0.5)), ["C3"])
        self.assertEqual(names(self.pick(pool, bank=1.0)), ["C2", "C3"])

    def test_owned_players_and_a_fourth_club_player_are_excluded(self):
        out = outgoing(team_id=1)
        squad = [out] + [SimpleNamespace(id=10 + i, team_id=7, price=5.0, position="MID") for i in range(3)]
        pool = [pool_entry(2, 5.0, 70.0, team_id=7), pool_entry(10, 5.0, 70.0), pool_entry(3, 5.0, 60.0, team_id=8)]
        self.assertEqual(names(self.pick(pool, out=out, squad=squad)), ["C3"])

    def test_the_outgoing_players_club_slot_is_freed(self):
        out = outgoing(team_id=7)
        squad = [out] + [SimpleNamespace(id=10 + i, team_id=7, price=5.0, position="MID") for i in range(2)]
        self.assertEqual(names(self.pick([pool_entry(2, 5.0, 60.0, team_id=7)], out=out, squad=squad)), ["C2"])

    def test_nothing_is_offered_only_when_nobody_is_eligible(self):
        self.assertEqual(self.pick([]), [])
        self.assertEqual(self.pick([pool_entry(2, 9.0, 70.0)]), [])      # over budget

    def test_options_carry_the_price_difference_and_the_tier(self):
        option = self.pick([pool_entry(2, 5.5, 60.0)], out=outgoing(price=6.0))[0]
        self.assertEqual(option["price_diff"], -0.5)
        self.assertEqual(option["ownership"], 10.0)

    def test_transfers_in_break_ties_and_mark_the_popular_pick(self):
        pool = [pool_entry(i, 5.0, 60.0, transfers_in=n) for i, n in
                enumerate([0, 100, 200, 300, 400, 500, 600, 700, 800, 90000], start=2)]
        options = self.pick(pool)
        self.assertEqual(names(options)[0], "C11")
        self.assertTrue(options[0]["popular"])
        self.assertFalse(any(o["popular"] for o in options[1:]))

    def test_popularity_changes_nothing_while_transfers_in_are_not_synced(self):
        options = self.pick([pool_entry(2, 5.0, 60.0), pool_entry(3, 5.0, 61.0)])
        self.assertEqual(names(options), ["C3", "C2"])
        self.assertFalse(any(o["popular"] for o in options))


class MoveOnNeedsAReplacementTests(SimpleTestCase):
    """get_squad_insights never shows "Time to move on" without a replacement to point at."""

    def insights(self, options):
        out = ev("Out", availability=0.0)
        out["price_pct"] = 50.0
        out["player"].code = None
        out["player"].total_points = 30
        redis = mock.MagicMock()
        redis.get.return_value = None
        patches = [
            mock.patch.object(si, "redis_client", redis),
            mock.patch.object(si, "_target_and_window",
                              return_value=(SimpleNamespace(fpl_id=10, name="GW10"), [7, 8, 9])),
            mock.patch.object(si, "_load_squad", return_value=({1: 1}, "GW9", 0, 0.5)),
            mock.patch.object(si, "_load_players", return_value=([out["player"]], [out["player"]])),
            mock.patch.object(si, "_collect_evals", return_value=([out], {})),
            mock.patch.object(si, "_classify", return_value=(None, (out, "unavailable", "strong"))),
            mock.patch.object(si, "_suggest_replacements", return_value=options),
            mock.patch.object(si, "_template_reason", return_value="reason"),
            mock.patch.object(si, "_rewrite_reason", side_effect=lambda text, lang: text),
        ]
        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)
        return si.get_squad_insights("123")["insights"]

    def test_no_replacement_means_no_move_on_card(self):
        with self.assertLogs(si.logger, level="WARNING"):
            self.assertEqual(self.insights([]), [])

    def test_a_replacement_keeps_the_card_and_travels_with_it(self):
        option = {"id": 2, "name": "Rudoni", "price": 5.0, "tier": "Top pick"}
        (card,) = self.insights([option])
        self.assertEqual((card["type"], card["replacement"], card["replacement_options"]),
                         ("move_on", option, [option]))
