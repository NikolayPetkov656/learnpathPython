from django import forms

from accounts.forms import BootstrapFormMixin

from .models import Review


class ReviewForm(BootstrapFormMixin, forms.ModelForm):
    placeholders = {
        "comment": "What worked well, and what could be better?",
    }

    class Meta:
        model = Review
        fields = ["rating", "comment"]

        labels = {
            "rating": "Your rating",
            "comment": "Your review",
        }

        widgets = {
            "comment": forms.Textarea(attrs={"rows": 4}),
        }

        error_messages = {
            "rating": {
                "required": "Please choose a rating.",
                "invalid_choice": "Choose a rating from 1 to 5.",
            },
            "comment": {
                "required": "Please write a short review.",
            },
        }
