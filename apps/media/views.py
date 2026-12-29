import mimetypes
from django.db import transaction
from django.http import FileResponse
from django.shortcuts import get_object_or_404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from .models import Post, PostMedia
from .serializers import PostSerializer
from apps.user.models import Connection
from drf_spectacular.utils import extend_schema
from drf_spectacular.utils import extend_schema, inline_serializer,OpenApiResponse
from rest_framework import serializers
from drf_spectacular.utils import  OpenApiTypes
from rest_framework.pagination import PageNumberPagination
from .pagination import PostPagination


def is_connected(user1, user2):

    return (
        Connection.objects.filter(sender=user1,receiver=user2,status='accepted').exists()
        or
        Connection.objects.filter(sender=user2,receiver=user1,status='accepted').exists()
    )


def can_view_post(user, post):

    if post.user_id == user.id:
        return True

    if post.visibility == 'public':
        return True

    if post.visibility == 'connections':
        return is_connected(user, post.user)

    return False

class PostCreateAPIView(APIView):
    
    permission_classes = [IsAuthenticated]
    parser_classes = [ MultiPartParser,FormParser,JSONParser]    
    
    @extend_schema(
    tags=["Post"],
    summary="Post Create",
    request=inline_serializer(
        name='PostCreateRequest',
        fields={
            'content': serializers.CharField(required=False),
            'visibility': serializers.ChoiceField(
                choices=['public', 'connections'], 
                default='public'
            ),
            'files': serializers.ListField(
                child=serializers.FileField(),
                required=False
            ),
        }
    ),
    responses={201: PostSerializer},)
    def post(self, request):
        serializer = PostSerializer(data=request.data)
        if serializer.is_valid():
            files = request.FILES.getlist('files')
            for file in files:
                if not (file.content_type.startswith('image/')
                    or file.content_type.startswith('video/')):
                    return Response(
                        {"error": "Only image and video files are allowed"},
                        status=status.HTTP_400_BAD_REQUEST)
            with transaction.atomic():

                post = serializer.save(user=request.user)
                for file in files:
                    if file.content_type.startswith('image/'):
                        media_type = 'image'
                    else:
                        media_type = 'video'

                    PostMedia.objects.create(
                        post=post,
                        file=file,
                        media_type=media_type
                    )

            response_serializer = PostSerializer(
                post,
                context={'request': request}
            )

            return Response(
                response_serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# Feed API
class PostFeedAPIView(APIView):

    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        tags=["Post"],
        summary="Get feeds All Post",
        request=PostSerializer,
        responses={201: PostSerializer}
        )
    def get(self, request):
        all_posts = Post.objects.all()
        feed_posts = []
        for post in all_posts:
            if can_view_post(request.user, post):
                feed_posts.append(post)
                
        serializer = PostSerializer(feed_posts,many=True, context={'request': request})
        return Response(serializer.data,status=status.HTTP_200_OK)


# Post Detail, Update and Delete
class PostDetailAPIView(APIView):

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    
    @extend_schema(
    tags=["Post"],
    summary="Get Post Details",
    responses={200: PostSerializer}
    )
    
    @extend_schema(
        tags=["Post"],
        summary="Get Post Details",
        responses={
            200: PostSerializer,
            403: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT,
        }
    )
    
    def get(self, request, id):
        post = get_object_or_404(Post, id=id)
        if not can_view_post(request.user, post):
            return Response({"detail": "You don't have permission to view this post."},
                status=status.HTTP_403_FORBIDDEN)
        serializer = PostSerializer(post,context={'request': request})

        return Response(serializer.data,status=status.HTTP_200_OK)
    
   
    @extend_schema(
        tags=["Post"],
        summary="Update Your Post",
        request=PostSerializer,
        responses={
        200: PostSerializer,
        400: OpenApiResponse(description="Validation error"),
        403: OpenApiResponse(description="Permission denied"),
        404: OpenApiResponse(description="Post not found")
            })
    def patch(self, request, id):
        post = get_object_or_404(Post, id=id)
        if post.user_id != request.user.id:
            return Response(
                {"detail": "You can edit your own post only."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = PostSerializer(post, data=request.data, partial=True)
        if serializer.is_valid():
            files = request.FILES.getlist('files')

            for file in files:
                if not (
                    file.content_type.startswith('image/')
                    or file.content_type.startswith('video/')
                ):
                    return Response(
                        {"error": "Only image and video files are allowed"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            with transaction.atomic():
                serializer.save()

                if files:
                    post.media.all().delete()

                    for file in files:
                        if file.content_type.startswith('image/'):
                            media_type = 'image'
                        else:
                            media_type = 'video'

                        PostMedia.objects.create(
                            post=post,
                            file=file,
                            media_type=media_type
                        )

            return Response(
                PostSerializer(post, context={'request': request}).data,
                status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
    tags=["Post"],
    summary="Delete Your Post",
    responses={
        204: OpenApiResponse(description="Post deleted successfully"),
        403: OpenApiResponse(description="Permission denied"),
        404: OpenApiResponse(description="Post not found")
    }
)
    def delete(self, request, id):
        post = get_object_or_404(Post, id=id)
        if post.user_id != request.user.id:
            return Response({"detail": "You can delete your own post only."},
                status=status.HTTP_403_FORBIDDEN)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    

class PostMediaAPIView(APIView):
    
    permission_classes = [IsAuthenticated]
    @extend_schema(
    tags=["Post"],
    summary="Delete Your Post",
    responses={
        204: OpenApiResponse(description="Post deleted successfully"),
        403: OpenApiResponse(description="Permission denied"),
        404: OpenApiResponse(description="Post not found")
    })
    def get(self, request, id):
        media = get_object_or_404(PostMedia,id=id)
        post = media.post
        if not can_view_post(request.user, post):
            return Response(
                {"detail": "You don't have permission to view this media."},
                status=status.HTTP_403_FORBIDDEN)

        content_type, _ = mimetypes.guess_type(media.file.name)

        return FileResponse(
            media.file.open('rb'),
            content_type=content_type or 'application/octet-stream'
        )
