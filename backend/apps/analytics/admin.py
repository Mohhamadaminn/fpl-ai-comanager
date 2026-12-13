from django.contrib import admin

from .models import FeatureUsageDaily
from .reports import ALLOWED_RANGES, build_report


@admin.register(FeatureUsageDaily)
class FeatureUsageDailyAdmin(admin.ModelAdmin):
    """Read-only. The changelist opens with a usage report (see the template), the raw rows follow."""

    change_list_template = "admin/analytics/featureusagedaily/change_list.html"
    list_display = ("date", "feature", "calls", "unique_visitors", "errors", "throttled")
    list_filter = ("feature", "date")
    ordering = ("-date", "feature")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        raw = request.GET.get("days", "")
        days = int(raw) if raw.isdigit() and int(raw) in ALLOWED_RANGES else 30
        if "days" in request.GET:
            # The changelist treats unknown query parameters as filters and redirects with ?e=1.
            request.GET = request.GET.copy()
            del request.GET["days"]
        context = dict(extra_context or {})
        context["report"] = build_report(days)
        context["ranges"] = ALLOWED_RANGES
        return super().changelist_view(request, context)
