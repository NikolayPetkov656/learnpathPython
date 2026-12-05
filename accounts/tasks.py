from celery import shared_task
from django.core.mail import send_mail

from .models import User


@shared_task(autoretry_for=(OSError,), retry_backoff=True, max_retries=3)
def send_welcome_email(user_id):
    user = User.objects.filter(pk=user_id).first()

    if user is None:
        return 0

    return send_mail(
        "Welcome to LearnPath",
        f"Hi {user.username},\n\n"
        "Thanks for joining LearnPath. Create a roadmap of your own, "
        "add learning steps and resources, or follow a roadmap "
        "from another learner to keep track of it.\n\n"
        "Happy learning!\n"
        "The LearnPath team\n",
        None,
        [user.email],
    )
