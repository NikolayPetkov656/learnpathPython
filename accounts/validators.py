from django.core.exceptions import ValidationError

MAX_AVATAR_SIZE_BYTES = 2 * 1024 * 1024


def validate_avatar_size(file):
    if file.size > MAX_AVATAR_SIZE_BYTES:
        raise ValidationError(
            "The avatar must not be larger than 2 MB.",
            code="avatar_too_large",
        )
