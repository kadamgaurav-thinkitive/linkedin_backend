
from django.conf import settings
from django.db import models

class Post(models.Model):
    
    user=models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="post_user"
    )
    content=models.TextField(blank=True,null=True)
    image=models.ImageField(upload_to="post/post_images/",blank=True,null=True)
    video=models.FileField(upload_to="post/post_video",blank=True,null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ["-created_at"]  
        
    def __str__(self):
        return f"Post by {self.author.email}"