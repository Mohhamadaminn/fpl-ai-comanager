from django.db import models


class FeatureUsageDaily(models.Model):
    """One row per (UTC day, feature): how often a feature was used and by how many visitors.

    Filled from Redis counters by `flush_usage_stats_task`. Holds no personal data: visitors are
    only counted (see recorder.py), never stored.
    """

    date = models.DateField()
    feature = models.CharField(max_length=32)
    calls = models.PositiveIntegerField(default=0)
    ok = models.PositiveIntegerField(default=0)            # 2xx / 3xx responses
    errors = models.PositiveIntegerField(default=0)        # 4xx (except 429) and 5xx responses
    throttled = models.PositiveIntegerField(default=0)     # 429 responses
    unique_visitors = models.PositiveIntegerField(default=0)   # approximate (HyperLogLog), per day
    total_duration_ms = models.BigIntegerField(default=0)  # summed over the `ok` calls

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["date", "feature"], name="analytics_unique_day_feature"),
        ]
        ordering = ["-date", "feature"]
        verbose_name = "feature usage (daily)"
        verbose_name_plural = "feature usage (daily)"

    def __str__(self):
        return f"{self.date} {self.feature}: {self.calls}"
