from django import forms

from accounts.forms import BootstrapFormMixin

from .models import Roadmap


class RoadmapForm(forms.ModelForm):
    class Meta:
        model = Roadmap
        fields = ["title", "description", "difficulty"]

        labels = {
            "title": "Roadmap title",
            "description": "What will you learn?",
            "difficulty": "Difficulty level",
        }

        help_texts = {
            "title": "Use between 3 and 100 characters.",
            "description": "Explain the goal using at least 10 characters.",
            "difficulty": "Choose the level that best matches this roadmap.",
        }

        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "For example: Django Fundamentals",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Describe the skills this roadmap covers.",
                }
            ),
            "difficulty": forms.Select(
                attrs={"class": "form-select"}
            ),
        }

        error_messages = {
            "title": {
                "required": "Please enter a roadmap title.",
            },
            "description": {
                "required": "Please describe the learning goal.",
            },
            "difficulty": {
                "required": "Please choose a difficulty level.",
                "invalid_choice": "Choose one of the available difficulty levels.",
            },
        }

    def clean_title(self):
        title = self.cleaned_data.get("title", "")
        return " ".join(title.split())


class RoadmapSearchForm(BootstrapFormMixin, forms.Form):
    SORT_CHOICES = [
        ("title", "Title"),
        ("newest", "Newest"),
        ("oldest", "Oldest"),
    ]

    placeholders = {"q": "Search titles and descriptions"}

    q = forms.CharField(
        label="Search roadmaps",
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={"type": "search"}),
    )
    difficulty = forms.ChoiceField(
        label="Difficulty",
        required=False,
        choices=[("", "All levels"), *Roadmap.Difficulty.choices],
    )
    sort = forms.ChoiceField(
        label="Sort by",
        required=False,
        choices=SORT_CHOICES,
        initial="title",
    )

    def clean_q(self):
        return " ".join(self.cleaned_data["q"].split())
