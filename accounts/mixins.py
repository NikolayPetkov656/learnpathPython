from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy

from .permissions import can_manage


class RedirectAuthenticatedMixin:
    authenticated_redirect_url = reverse_lazy("home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.authenticated_redirect_url)

        return super().dispatch(request, *args, **kwargs)


class OwnerOrPermissionRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    manage_action = "change"

    def test_func(self):
        return can_manage(
            self.request.user,
            self.get_object(),
            self.manage_action,
        )


class SetOwnerMixin:
    def form_valid(self, form):
        form.instance.owner = self.request.user

        return super().form_valid(form)
