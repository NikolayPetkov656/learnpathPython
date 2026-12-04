from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.generic import CreateView, DeleteView

from accounts.mixins import OwnerOrPermissionRequiredMixin
from roadmaps.models import Roadmap

from .forms import ReviewForm
from .models import Review


class ReviewCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Review
    form_class = ReviewForm
    template_name = "reviews/review_create.html"
    success_message = "Your review has been added."

    def dispatch(self, request, *args, **kwargs):
        self.roadmap = get_object_or_404(Roadmap, pk=kwargs["roadmap_pk"])

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["roadmap"] = self.roadmap

        return context

    def form_valid(self, form):
        already_reviewed = Review.objects.filter(
            roadmap=self.roadmap,
            author=self.request.user,
        ).exists()

        if already_reviewed:
            form.add_error(None, "You have already reviewed this roadmap.")

            return self.form_invalid(form)

        form.instance.roadmap = self.roadmap
        form.instance.author = self.request.user

        return super().form_valid(form)

    def get_success_url(self):
        return reverse("roadmaps:detail", kwargs={"pk": self.roadmap.pk})


class ReviewDeleteView(
    OwnerOrPermissionRequiredMixin, SuccessMessageMixin, DeleteView
):
    model = Review
    template_name = "reviews/review_confirm_delete.html"
    context_object_name = "review"
    manage_action = "delete"
    success_message = "The review has been deleted."

    def get_queryset(self):
        return super().get_queryset().select_related("roadmap")

    def get_success_url(self):
        return reverse(
            "roadmaps:detail",
            kwargs={"pk": self.object.roadmap_id},
        )
