from django.apps import AppConfig
from django.db.models.signals import post_save


class AccountsConfig(AppConfig):
    name = "accounts"

    def ready(self):
        from .signals import create_profile_for_new_user

        post_save.connect(
            create_profile_for_new_user,
            sender=self.get_model("User"),
            dispatch_uid="accounts.create_profile_for_new_user",
        )
