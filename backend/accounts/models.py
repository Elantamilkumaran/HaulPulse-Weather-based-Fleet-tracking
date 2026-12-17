"""User profile model for Spotter AI."""

from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Stores logistics operator preferences and company metadata."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    company_name = models.CharField(max_length=120, blank=True, default="")
    default_load_weight_lb = models.PositiveIntegerField(default=40000)
    default_checkpoint_interval = models.PositiveSmallIntegerField(default=25)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Profile({self.user.email})"
