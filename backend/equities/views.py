from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from equities.models import Equity
from equities.serializers import EquityDetailSerializer, EquityListSerializer
from news.models import NewsArticle
from news.serializers import NewsArticleSerializer


class EquityViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Equity.objects.filter(is_active=True)
    lookup_field = "ticker"
    lookup_value_regex = r"[A-Za-z0-9\.\-]+"

    def get_serializer_class(self):
        if self.action == "retrieve":
            return EquityDetailSerializer
        return EquityListSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(ticker__icontains=search) | qs.filter(name__icontains=search)
        ordering = self.request.query_params.get("ordering")
        if ordering in {"ticker", "-ticker", "name", "-name"}:
            qs = qs.order_by(ordering)
        return qs

    @action(detail=True, methods=["get"])
    def news(self, request, ticker=None):
        equity = self.get_object()
        articles = (
            NewsArticle.objects.filter(equity=equity)
            .prefetch_related("sentiment_scores")
            .order_by("-published_at")[:50]
        )
        serializer = NewsArticleSerializer(articles, many=True)
        return Response(serializer.data)
