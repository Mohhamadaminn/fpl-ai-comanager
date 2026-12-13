import datetime

from django.db.models import Sum

from .models import FeatureUsageDaily
from .recorder import FEATURES, FEATURE_LABELS, _utc_today

ALLOWED_RANGES = (7, 30, 90)


def build_report(days=30, today=None):
    """Totals per feature plus a per-day table, for the last `days` days (UTC, today included)."""
    today = today or _utc_today()
    start = today - datetime.timedelta(days=days - 1)
    rows = list(FeatureUsageDaily.objects.filter(date__gte=start, date__lte=today))

    totals = {
        r["feature"]: r
        for r in FeatureUsageDaily.objects.filter(date__gte=start, date__lte=today)
        .values("feature")
        .annotate(
            calls=Sum("calls"), ok=Sum("ok"), errors=Sum("errors"), throttled=Sum("throttled"),
            visitors=Sum("unique_visitors"), duration=Sum("total_duration_ms"),
        )
    }
    visit_visitors = (totals.get("visit") or {}).get("visitors") or 0

    features = []
    for feature in FEATURES:
        t = totals.get(feature) or {}
        ok = t.get("ok") or 0
        visitors = t.get("visitors") or 0
        features.append({
            "feature": feature,
            "label": FEATURE_LABELS[feature],
            "calls": t.get("calls") or 0,
            "errors": t.get("errors") or 0,
            "throttled": t.get("throttled") or 0,
            "visitor_days": visitors,
            "avg_ms": round((t.get("duration") or 0) / ok) if ok else None,
            # Share of the visitor-days that also used this feature (the visit beacon is the base).
            "share": (min(100, round(100 * visitors / visit_visitors))
                      if feature != "visit" and visit_visitors else None),
        })

    by_day = {(r.date, r.feature): r for r in rows}
    peak = {f: max([r.calls for r in rows if r.feature == f] or [0]) for f in FEATURES}
    daily = []
    for offset in range(days):
        day = today - datetime.timedelta(days=offset)
        cells = []
        for feature in FEATURES:
            r = by_day.get((day, feature))
            calls = r.calls if r else 0
            cells.append({
                "calls": calls,
                "visitors": r.unique_visitors if r else 0,
                "bar": round(100 * calls / peak[feature]) if peak[feature] else 0,
            })
        daily.append({"date": day, "cells": cells})

    return {
        "days": days,
        "start": start,
        "end": today,
        "feature_labels": [FEATURE_LABELS[f] for f in FEATURES],
        "features": features,
        "daily": daily,
    }
