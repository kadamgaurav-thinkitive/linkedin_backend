from django.urls import path
from .views import (
    PostCreateAPIView,
    PostFeedAPIView,
    PostDetailAPIView,
    PostMediaAPIView
)

urlpatterns = [
    path('posts/', PostCreateAPIView.as_view(), name='post-create'),
    path('posts/feed/', PostFeedAPIView.as_view(), name='post-feed'),
    path('posts/<int:id>/', PostDetailAPIView.as_view(), name='post-detail'),
    path('post-media/<int:id>/', PostMediaAPIView.as_view(), name='post-media'),
]