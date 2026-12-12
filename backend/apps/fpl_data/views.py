from django.db.models import Case, IntegerField, Value, When
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Player, Team
from .serializers import (
    PlayerListSerializer, TeamListSerializer, ComparePlayersRequestSerializer, SquadInsightsRequestSerializer,
    SquadExpectedPointsRequestSerializer,
)
from .squad_insights import get_squad_insights
from .expected_points import get_squad_expected_points
from .compare_engine import compare_players
from .i18n import error_message
from .throttles import LLMBurstThrottle, LLMDailyThrottle, PublicReadThrottle

POSITIONS = {"GKP", "DEF", "MID", "FWD"}
MAX_SEARCH_LENGTH = 50
MAX_PAGE = 100          # 2,500 players at 25 per page: far more than exist

POSITION_ORDER = ["GKP", "DEF", "MID", "FWD"]

SORT_FIELDS = {
    "total_points": "-total_points",
    "form": "-form",
    "price": "-price",
    "price_asc": "price",
    "selected_by_percent": "-selected_by_percent",
    "name": "web_name",
}


class PlayerListView(APIView):
    throttle_classes = [PublicReadThrottle]

    def get(self, request):
        search = request.query_params.get("search", "").strip()[:MAX_SEARCH_LENGTH]
        position = request.query_params.get("position", "").strip().upper()
        team_id = request.query_params.get("team", "").strip()
        sort = request.query_params.get("sort", "total_points").strip()
        # Bad input is a 400, not a server error (int("abc") and team_id="abc" used to raise 500s).
        if position and position not in POSITIONS:
            return Response({"error": "Invalid position."}, status=status.HTTP_400_BAD_REQUEST)
        if team_id and not (team_id.isascii() and team_id.isdigit() and len(team_id) <= 9):
            return Response({"error": "Invalid team."}, status=status.HTTP_400_BAD_REQUEST)
        raw_page = request.query_params.get("page", "1").strip()
        if not (raw_page.isascii() and raw_page.isdigit() and len(raw_page) <= 4):
            return Response({"error": "Invalid page."}, status=status.HTTP_400_BAD_REQUEST)
        page = min(max(int(raw_page), 1), MAX_PAGE)
        page_size = 25

        qs = Player.objects.select_related("team")

        if search:
            qs = qs.filter(web_name__icontains=search)
        if position:
            qs = qs.filter(position=position)
        if team_id:
            qs = qs.filter(team_id=team_id)

        order_by = SORT_FIELDS.get(sort, "-total_points")
        if team_id and not position:
            # A whole club: keep the positions together (goalkeepers, defenders, midfielders, forwards) and
            # apply the chosen sort inside each position, instead of mixing the positions by that sort.
            qs = qs.annotate(position_rank=Case(
                *[When(position=p, then=Value(i)) for i, p in enumerate(POSITION_ORDER)],
                default=Value(len(POSITION_ORDER)), output_field=IntegerField(),
            )).order_by("position_rank", order_by, "id")
        else:
            qs = qs.order_by(order_by)

        total = qs.count()
        start = (page - 1) * page_size
        results = qs[start:start + page_size]

        return Response({
            "results": PlayerListSerializer(results, many=True).data,
            "total": total,
            "page": page,
            "has_more": start + page_size < total,
        })


class TeamListView(APIView):
    throttle_classes = [PublicReadThrottle]

    def get(self, request):
        teams = Team.objects.all().order_by("name")
        return Response(TeamListSerializer(teams, many=True).data)


class ComparePlayersView(APIView):
    throttle_classes = [LLMBurstThrottle, LLMDailyThrottle]

    def post(self, request):
        req = ComparePlayersRequestSerializer(data=request.data)
        req.is_valid(raise_exception=True)

        try:
            result = compare_players(
                req.validated_data["player_a_id"],
                req.validated_data["player_b_id"],
                req.validated_data["lang"],
                req.validated_data["horizon"],
            )
        except ValueError as e:
            return Response({"error": error_message(e, req.validated_data["lang"])}, status=status.HTTP_400_BAD_REQUEST)


        return Response(result)


class SquadInsightsView(APIView):
    throttle_classes = [LLMBurstThrottle, LLMDailyThrottle]

    def post(self, request):
        req = SquadInsightsRequestSerializer(data=request.data)
        req.is_valid(raise_exception=True)
 
        try:
            result = get_squad_insights(req.validated_data["team"], req.validated_data["lang"])
        except ValueError as e:
            return Response({"error": error_message(e, req.validated_data["lang"])}, status=status.HTTP_400_BAD_REQUEST)
 
        return Response(result)


class SquadExpectedPointsView(APIView):
    """Expected points and a P10-P90 range for every player of a squad (no LLM involved).
    It still calls the FPL API to read the squad, so it shares the per-IP limits of the other
    squad endpoint."""
    throttle_classes = [LLMBurstThrottle, LLMDailyThrottle]

    def post(self, request):
        req = SquadExpectedPointsRequestSerializer(data=request.data)
        req.is_valid(raise_exception=True)

        try:
            result = get_squad_expected_points(req.validated_data["team"], req.validated_data["lang"])
        except ValueError as e:
            return Response({"error": error_message(e, req.validated_data["lang"])}, status=status.HTTP_400_BAD_REQUEST)

        return Response(result)
