from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image


def build_png_upload(name="avatar.png"):
    buffer = BytesIO()
    Image.new("RGB", (12, 12), "teal").save(buffer, format="PNG")

    return SimpleUploadedFile(
        name,
        buffer.getvalue(),
        content_type="image/png",
    )
