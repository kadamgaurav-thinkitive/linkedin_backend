from django.conf import settings
from django.db import models


class Post(models.Model):

    VISIBILITY_CHOICES = (
        ('public', 'Public'),
        ('connections', 'Connections Only'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='posts')
    content = models.TextField(blank=True, null=True)
    visibility = models.CharField(max_length=20,choices=VISIBILITY_CHOICES,default='public')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Post by {self.user.email}"


class PostMedia(models.Model):

    MEDIA_CHOICES = (
        ('image', 'Image'),
        ('video', 'Video'),)

    post = models.ForeignKey(Post,on_delete=models.CASCADE,related_name='media')
    file = models.FileField(upload_to='posts/media/')
    media_type = models.CharField(max_length=10,choices=MEDIA_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.media_type} - Post {self.post.id}"