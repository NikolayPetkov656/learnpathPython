from rest_framework.routers import DefaultRouter

from .api_views import RoadmapViewSet


router = DefaultRouter()
router.register("roadmaps", RoadmapViewSet, basename="roadmap")

urlpatterns = router.urls
