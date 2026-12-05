import logging

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, UpdateView
from kombu.exceptions import OperationalError

from .forms import LoginForm, ProfileForm, RegisterForm
from .mixins import RedirectAuthenticatedMixin
from .models import Profile, User
from .tasks import send_welcome_email

logger = logging.getLogger(__name__)


class RegisterView(RedirectAuthenticatedMixin, CreateView):
    model = User
    form_class = RegisterForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("home")

    def form_valid(self, form):
        response = super().form_valid(form)

        login(self.request, self.object)

        try:
            send_welcome_email.delay(self.object.pk)
        except OperationalError:
            logger.exception("Could not queue the welcome email.")

        messages.success(
            self.request,
            f"Welcome to LearnPath, {self.object.username}! "
            "Your account is ready.",
        )

        return response


class UserLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)

        messages.success(
            self.request,
            f"Welcome back, {form.get_user().username}!",
        )

        return response


class ProfileDetailView(DetailView):
    model = User
    template_name = "accounts/profile_detail.html"
    context_object_name = "profile_user"
    slug_field = "username"
    slug_url_kwarg = "username"

    def get_queryset(self):
        return super().get_queryset().select_related("profile")


class ProfileUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    form_class = ProfileForm
    template_name = "accounts/profile_edit.html"
    success_message = "Your profile has been updated."

    def get_object(self, queryset=None):
        profile, _ = Profile.objects.select_related("user").get_or_create(
            user=self.request.user
        )

        return profile

    def get_success_url(self):
        return reverse(
            "accounts:profile-detail",
            kwargs={"username": self.request.user.username},
        )
