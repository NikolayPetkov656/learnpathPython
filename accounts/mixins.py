from django.shortcuts import redirect
from django.urls import reverse_lazy


class RedirectAuthenticatedMixin:
    authenticated_redirect_url = reverse_lazy("home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.authenticated_redirect_url)

        return super().dispatch(request, *args, **kwargs)
