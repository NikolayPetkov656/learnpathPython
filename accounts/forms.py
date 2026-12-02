from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction

from .models import Profile, User
from .validators import validate_avatar_size


class BootstrapFormMixin:
    placeholders = {}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for name, field in self.fields.items():
            widget = field.widget

            if isinstance(widget, forms.CheckboxInput):
                css_class = "form-check-input"
            elif isinstance(widget, forms.Select):
                css_class = "form-select"
            else:
                css_class = "form-control"

            widget.attrs["class"] = (
                f"{widget.attrs.get('class', '')} {css_class}".strip()
            )

            if name in self.placeholders:
                widget.attrs["placeholder"] = self.placeholders[name]


class RegisterForm(BootstrapFormMixin, UserCreationForm):
    placeholders = {
        "username": "For example: maria_learns",
        "email": "name@example.com",
        "password1": "Choose a strong password",
        "password2": "Repeat the password",
    }

    error_messages = {
        **UserCreationForm.error_messages,
        "password_mismatch": "The two passwords do not match.",
    }

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "email"]

        labels = {
            "username": "Username",
            "email": "Email address",
        }

        help_texts = {
            "username": "Letters, digits and @/./+/-/_ only. Up to 150 characters.",
            "email": "We will use this address to contact you.",
        }

        error_messages = {
            "username": {
                "required": "Please choose a username.",
                "unique": "This username is already taken.",
            },
            "email": {
                "required": "Please enter your email address.",
                "invalid": "Enter a valid email address, such as name@example.com.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["password1"].label = "Password"
        self.fields["password2"].label = "Confirm password"
        self.fields["password2"].help_text = "Enter the same password again."
        self.fields["password1"].error_messages["required"] = (
            "Please choose a password."
        )
        self.fields["password2"].error_messages["required"] = (
            "Please repeat your password."
        )


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    placeholders = {
        "username": "Your username",
        "password": "Your password",
    }

    error_messages = {
        "invalid_login": "The username or password you entered is incorrect.",
        "inactive": "This account is inactive.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["username"].label = "Username"
        self.fields["password"].label = "Password"
        self.fields["username"].error_messages["required"] = (
            "Please enter your username."
        )
        self.fields["password"].error_messages["required"] = (
            "Please enter your password."
        )


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    username = forms.CharField(
        label="Username",
        required=False,
        disabled=True,
        help_text="Your username cannot be changed.",
    )
    first_name = forms.CharField(
        label="First name",
        max_length=150,
        required=False,
    )
    last_name = forms.CharField(
        label="Last name",
        max_length=150,
        required=False,
    )

    field_order = [
        "username",
        "first_name",
        "last_name",
        "avatar",
        "learning_goal",
        "bio",
    ]

    placeholders = {
        "first_name": "Your first name",
        "last_name": "Your last name",
        "learning_goal": "For example: Become a backend developer",
        "bio": "Share a few words about your learning journey.",
    }

    class Meta:
        model = Profile
        fields = ["avatar", "learning_goal", "bio"]

        labels = {
            "avatar": "Profile picture",
            "learning_goal": "Current learning goal",
            "bio": "About me",
        }

        widgets = {
            "bio": forms.Textarea(attrs={"rows": 4}),
        }

        error_messages = {
            "avatar": {
                "invalid_image": "Upload a valid JPG, PNG or WebP image.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        user = self.instance.user

        self.initial.update(
            {
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
            }
        )

        self.fields["avatar"].validators.append(validate_avatar_size)

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user

        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]

        if commit:
            with transaction.atomic():
                user.save()
                profile.save()

        return profile
