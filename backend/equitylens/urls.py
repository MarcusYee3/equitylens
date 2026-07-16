from django.urls import include, path
from rest_framework.routers import DefaultRouter

from equities.views import EquityViewSet
from sentiment.views import BenchmarkRunViewSet, ScoringJobViewSet

router = DefaultRouter()
router.register("equities", EquityViewSet, basename="equity")
router.register("scoring-jobs", ScoringJobViewSet, basename="scoring-job")
router.register("benchmark-runs", BenchmarkRunViewSet, basename="benchmark-run")

urlpatterns = [
    path("api/", include(router.urls)),
]
