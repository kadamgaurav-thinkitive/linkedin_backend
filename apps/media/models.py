from django.conf import settings
from django.db import models
from apps.core.models import BaseModel
from apps.user.models import Profile

class Post(BaseModel):
    VISIBILITY_CHOICES = (
        ('public', 'Public'),
        ('connections', 'Connections Only'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='posts')
    profile = models.ForeignKey(
            Profile,
            on_delete=models.CASCADE,
            related_name="posts"
        )
    content = models.TextField(blank=True, null=True)
    visibility = models.CharField(max_length=20,choices=VISIBILITY_CHOICES,default='public')
    

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Post by {self.user.email}"


class PostMedia(BaseModel):

    MEDIA_CHOICES = (
        ('image', 'Image'),
        ('video', 'Video'),)

    post = models.ForeignKey(Post,on_delete=models.CASCADE,related_name='media')
    file = models.FileField(upload_to='posts/media/')
    media_type = models.CharField(max_length=10,choices=MEDIA_CHOICES)

    def __str__(self):
        return f"{self.media_type} - Post {self.post.id}"