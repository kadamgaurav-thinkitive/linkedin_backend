from django.conf import settings
from django.db import models


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    headline = models.CharField(max_length=220, blank=True)
    bio = models.TextField(blank=True)
    location = models.CharField(max_length=120, blank=True)
    current_company = models.CharField(max_length=150, blank=True)
    skills = models.CharField(max_length=255, blank=True)
    avatar = models.ImageField(upload_to="profiles/avatars/", null=True, blank=True)
    cover_photo = models.ImageField(upload_to="profiles/covers/", null=True, blank=True)
    open_to_work = models.BooleanField(default=False)
    website_url = models.URLField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.email
