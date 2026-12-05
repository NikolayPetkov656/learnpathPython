from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly

from accounts.permissions import CanManageOrReadOnly

from .models import Roadmap
from .serializers import RoadmapSerializer


class RoadmapViewSet(viewsets.ModelViewSet):
    serializer_class = RoadmapSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, CanManageOrReadOnly]

    def get_queryset(self):
        return Roadmap.objects.select_related("owner").prefetch_related(
            "steps"
        )

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
