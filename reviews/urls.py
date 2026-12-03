from django.urls import path

from .views import ReviewCreateView, ReviewDeleteView


app_name = "reviews"

urlpatterns = [
    path(
        "roadmap/<int:roadmap_pk>/add/",
        ReviewCreateView.as_view(),
        name="create",
    ),
    path("<int:pk>/delete/", ReviewDeleteView.as_view(), name="delete"),
]
