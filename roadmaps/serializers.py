from rest_framework import serializers

from steps.models import Step

from .models import Roadmap


class StepSerializer(serializers.ModelSerializer):
    class Meta:
        model = Step
        fields = ["id", "title", "description", "position", "is_completed"]


class RoadmapSerializer(serializers.ModelSerializer):
    owner = serializers.StringRelatedField()
    followers_count = serializers.IntegerField(
        source="followers.count", read_only=True
    )
    progress_percentage = serializers.IntegerField(read_only=True)
    steps = StepSerializer(many=True, read_only=True)

    class Meta:
        model = Roadmap
        fields = [
            "id",
            "title",
            "description",
            "difficulty",
            "owner",
            "created_at",
            "followers_count",
            "progress_percentage",
            "steps",
        ]
        read_only_fields = ["created_at"]
