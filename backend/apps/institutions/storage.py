from django.conf import settings
from django.core.files.storage import FileSystemStorage


class PrivateLearningSubmissionStorage(FileSystemStorage):
    """Private local storage for LMS submissions; files have no public URL."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("location", settings.PRIVATE_MEDIA_ROOT)
        kwargs.setdefault("file_permissions_mode", 0o600)
        kwargs.setdefault("directory_permissions_mode", 0o700)
        kwargs["base_url"] = None
        super().__init__(*args, **kwargs)

    def url(self, name):
        raise ValueError("Learning submissions do not have public URLs.")

    def __str__(self):
        return "Private learning submission storage"
