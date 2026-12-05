from celery import shared_task
from django.core.mail import send_mail
from django.db.models import Count, F, Prefetch, Q

from accounts.models import User

from .models import Roadmap


@shared_task
def send_weekly_digest():
    unfinished = Roadmap.objects.annotate(
        total=Count("steps"),
        done=Count("steps", filter=Q(steps__is_completed=True)),
    ).filter(total__gt=F("done"))

    users = (
        User.objects.filter(
            is_active=True,
            followed_roadmaps__isnull=False,
        )
        .exclude(email="")
        .distinct()
        .prefetch_related(
            Prefetch(
                "followed_roadmaps",
                queryset=unfinished,
                to_attr="open_roadmaps",
            )
        )
    )

    sent = 0

    for user in users:
        if not user.open_roadmaps:
            continue

        summary = "\n".join(
            f"- {roadmap.title}: {roadmap.done} of {roadmap.total} done"
            for roadmap in user.open_roadmaps
        )

        sent += send_mail(
            "Your weekly LearnPath digest",
            f"Hi {user.username},\n\n"
            "These roadmaps you follow still have steps to do:\n\n"
            f"{summary}\n\n"
            "Keep going!\n",
            None,
            [user.email],
        )

    return sent
