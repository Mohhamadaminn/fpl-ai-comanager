import datetime
from unittest import mock

import fakeredis
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.analytics import recorder
from apps.analytics.models import FeatureUsageDaily
from apps.analytics.reports import build_report

LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
DAY = datetime.date(2026, 12, 7)


@override_settings(CACHES=LOCMEM)
class RedisTestCase(TestCase):
    def setUp(self):
        self.redis = fakeredis.FakeRedis()
        patcher = mock.patch.object(recorder, "_redis", return_value=self.redis)
        patcher.start()
        self.addCleanup(patcher.stop)
        day = mock.patch.object(recorder, "_utc_today", return_value=DAY)
        day.start()
        self.addCleanup(day.stop)
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = APIClient()


class MiddlewareTests(RedisTestCase):
    def _post(self, url, body=None, ip="203.0.113.9"):
        return self.client.post(url, body or {}, format="json", HTTP_X_FORWARDED_FOR=ip)

    def _counts(self, feature):
        raw = self.redis.hgetall(recorder.counter_key(DAY, feature))
        return {k.decode(): int(v) for k, v in raw.items()}

    def test_visit_beacon_is_counted_and_returns_204(self):
        self.assertEqual(self._post("/api/visit/").status_code, 204)
        self.assertEqual(self._counts("visit")["calls"], 1)
        self.assertEqual(self._counts("visit")["ok"], 1)

    def test_follow_banner_click_is_counted(self):
        self.assertEqual(self._post("/api/follow-click/").status_code, 204)
        self.assertEqual(self._counts("instagram_click")["calls"], 1)

    def test_feature_call_is_counted_with_duration(self):
        with mock.patch("apps.fpl_data.views.compare_players", return_value={"ok": True}):
            self._post("/api/compare-players/", {"player_a_id": 1, "player_b_id": 2})
        counts = self._counts("compare")
        self.assertEqual((counts["calls"], counts["ok"]), (1, 1))
        self.assertIn("dur_ms", counts)

    def test_validation_error_counts_as_error(self):
        self.assertEqual(self._post("/api/compare-players/", {}).status_code, 400)
        counts = self._counts("compare")
        self.assertEqual((counts["calls"], counts["errors"]), (1, 1))
        self.assertNotIn("ok", counts)

    def test_throttled_request_counts_as_throttled(self):
        with mock.patch.dict(
            "rest_framework.throttling.SimpleRateThrottle.THROTTLE_RATES",
            {"llm_burst": "1/min", "llm_daily": "100/day"},
        ), mock.patch("apps.fpl_data.views.compare_players", return_value={"ok": True}):
            body = {"player_a_id": 1, "player_b_id": 2}
            self._post("/api/compare-players/", body)
            self.assertEqual(self._post("/api/compare-players/", body).status_code, 429)
        counts = self._counts("compare")
        self.assertEqual((counts["calls"], counts["ok"], counts["throttled"]), (2, 1, 1))

    def test_get_and_unrelated_paths_are_not_counted(self):
        self.client.get("/api/teams/")
        self.assertEqual(self.redis.keys("an:*"), [])

    @override_settings(ANALYTICS_ENABLED=False)
    def test_can_be_switched_off(self):
        self._post("/api/visit/")
        self.assertEqual(self.redis.keys("an:*"), [])

    def test_redis_failure_does_not_break_the_request(self):
        with mock.patch.object(recorder, "_redis", side_effect=ConnectionError("down")):
            with self.assertLogs("apps.analytics.middleware", "WARNING"):
                self.assertEqual(self._post("/api/visit/").status_code, 204)

    def test_unique_visitors_are_counted_once_per_ip(self):
        for ip in ("203.0.113.9", "203.0.113.9", "198.51.100.7"):
            self._post("/api/visit/", ip=ip)
        self.assertEqual(self.redis.pfcount(recorder.visitors_key(DAY, "visit")), 2)

    def test_no_raw_ip_is_stored_in_redis(self):
        self._post("/api/visit/", ip="203.0.113.9")
        for key in self.redis.keys("an:*"):
            self.assertNotIn(b"203.0.113.9", key)
            if self.redis.type(key) == b"hash":
                self.assertNotIn(b"203.0.113.9", b"".join(self.redis.hgetall(key).keys()))
        self.assertNotIn(b"203.0.113.9", self.redis.dump(recorder.visitors_key(DAY, "visit")))

    def test_visitor_hash_changes_every_day_and_is_not_the_ip(self):
        a = recorder.visitor_hash("203.0.113.9", DAY)
        b = recorder.visitor_hash("203.0.113.9", DAY + datetime.timedelta(days=1))
        self.assertNotEqual(a, b)
        self.assertNotIn("203.0.113.9", a)


class FlushTests(RedisTestCase):
    def _hit(self, feature, status=200, ip="203.0.113.9", ms=100):
        recorder.record(feature, status, ms, ip)

    def test_flush_writes_totals(self):
        self._hit("compare", ms=100)
        self._hit("compare", ms=300, ip="198.51.100.7")
        self._hit("compare", status=500)
        self._hit("compare", status=429)
        recorder.flush_to_db()
        row = FeatureUsageDaily.objects.get(date=DAY, feature="compare")
        self.assertEqual(
            (row.calls, row.ok, row.errors, row.throttled, row.total_duration_ms, row.unique_visitors),
            (4, 2, 1, 1, 400, 2),
        )

    def test_flush_is_idempotent_and_picks_up_new_hits(self):
        self._hit("squad_xp")
        recorder.flush_to_db()
        recorder.flush_to_db()
        self.assertEqual(FeatureUsageDaily.objects.get(feature="squad_xp").calls, 1)
        self._hit("squad_xp")
        recorder.flush_to_db()
        self.assertEqual(FeatureUsageDaily.objects.get(feature="squad_xp").calls, 2)
        self.assertEqual(FeatureUsageDaily.objects.filter(feature="squad_xp").count(), 1)

    def test_flush_never_lowers_saved_numbers_after_redis_data_loss(self):
        FeatureUsageDaily.objects.create(date=DAY, feature="visit", calls=50, ok=50, unique_visitors=20)
        self._hit("visit")
        recorder.flush_to_db()
        self.assertEqual(FeatureUsageDaily.objects.get(feature="visit").calls, 50)

    def test_flush_with_nothing_recorded_writes_nothing(self):
        self.assertEqual(recorder.flush_to_db(), 0)
        self.assertEqual(FeatureUsageDaily.objects.count(), 0)

    def test_celery_task_runs_the_flush(self):
        from apps.analytics.tasks import flush_usage_stats_task
        self._hit("visit")
        self.assertEqual(flush_usage_stats_task(), 1)


class ReportTests(TestCase):
    def test_report_totals_share_and_daily_rows(self):
        FeatureUsageDaily.objects.create(date=DAY, feature="visit", calls=10, ok=10, unique_visitors=8)
        FeatureUsageDaily.objects.create(
            date=DAY, feature="compare", calls=4, ok=3, errors=1, unique_visitors=2, total_duration_ms=900,
        )
        FeatureUsageDaily.objects.create(  # outside the 7-day window
            date=DAY - datetime.timedelta(days=30), feature="compare", calls=99, ok=99, unique_visitors=99,
        )
        report = build_report(7, today=DAY)
        by_feature = {f["feature"]: f for f in report["features"]}
        self.assertEqual(by_feature["compare"]["calls"], 4)
        self.assertEqual(by_feature["compare"]["avg_ms"], 300)
        self.assertEqual(by_feature["compare"]["share"], 25)
        self.assertIsNone(by_feature["visit"]["share"])
        self.assertEqual(by_feature["squad_xp"]["calls"], 0)
        self.assertEqual(len(report["daily"]), 7)
        self.assertEqual(report["daily"][0]["date"], DAY)

    def test_empty_report_does_not_divide_by_zero(self):
        report = build_report(30, today=DAY)
        self.assertTrue(all(f["calls"] == 0 for f in report["features"]))


class AdminTests(TestCase):
    def test_changelist_shows_the_report_to_staff_only(self):
        User = get_user_model()
        FeatureUsageDaily.objects.create(date=DAY, feature="visit", calls=3, ok=3, unique_visitors=2)
        url = "/admin/analytics/featureusagedaily/"
        self.assertEqual(self.client.get(url).status_code, 302)  # sent to the login page
        admin = User.objects.create_superuser(email="a@example.com", password="pw-12345-x")
        self.client.force_login(admin)
        response = self.client.get(url + "?days=7")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Site visits")
        self.assertContains(response, "Visitor-days")
        self.assertEqual(response.context["report"]["days"], 7)
        self.assertEqual(self.client.get(url + "add/").status_code, 403)
