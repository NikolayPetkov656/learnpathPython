from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import (
    ProfileDetailView,
    ProfileUpdateView,
    RegisterView,
    UserLoginView,
)


app_name = "accounts"

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", UserLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("profile/", ProfileUpdateView.as_view(), name="profile-edit"),
    path(
        "users/<str:username>/",
        ProfileDetailView.as_view(),
        name="profile-detail",
    ),
]
