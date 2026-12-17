from django.conf import settings
from django.db import models
from apps.user.models import BaseModel


class Post(models.Model,BaseModel):
    VISIBILITY_CHOICES = (
        ("PUBLIC", "Public"),
        ("CONNECTIONS_ONLY", "Connections Only"),
    )

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posts",
    )
    content = models.TextField()
    media_file = models.FileField(upload_to="posts/media/", null=True, blank=True)
    visibility = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default="PUBLIC")
    likes_count = models.PositiveIntegerField(default=0)
    comments_count = models.PositiveIntegerField(default=0)

    # created_at = models.DateTimeField(auto_now_add=True)
    # updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Post by {self.author.email}"
