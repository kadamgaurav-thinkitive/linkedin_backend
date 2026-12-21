from rest_framework import serializers
from .models import Post, PostMedia

class PostMediaSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    
    class Meta:
        model = PostMedia  
        fields = ['id', 'media_type', 'file_url', 'created_at']  
    
    def get_file_url(self, obj):
        request = self.context.get('request')

        if request:
            return request.build_absolute_uri(
                f'/apipost/post-media/{obj.id}/'
            )

        return None



class PostSerializer(serializers.ModelSerializer):

    media = PostMediaSerializer(many=True, read_only=True)

    class Meta:
        model = Post
        fields = [ 'id','user','content','visibility','media','created_at','updated_at']

        read_only_fields = ['id','user','created_at','updated_at']
