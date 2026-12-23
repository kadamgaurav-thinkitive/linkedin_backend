from rest_framework import serializers
from .models import User, Profile, Education, Experience , Connection
from django.contrib.auth.password_validation import validate_password
from django.db.models import Q
from apps.media.serializers import PostSerializer


class RegisterSerializer(serializers.Serializer):
    
    first_name = serializers.CharField(max_length = 100)
    last_name = serializers.CharField(max_length = 100)
    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                "Email already registered."
            )

        return value

    def validate_password(self, value):
        if len(value) < 8:
            raise serializers.ValidationError(
                "Password must be at least 8 characters."
            )

        return value
    
class ResendRegistrationLoginOtpSerializer(serializers.Serializer):
    
    email = serializers.EmailField()
    

class VerifyOTPSerializer(serializers.Serializer):

    email = serializers.EmailField()

    otp = serializers.CharField(
        min_length=6,
        max_length=6
    )

class LoginSerializer(serializers.Serializer):

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):

        email = data.get('email')
        password = data.get('password')

        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                "Invalid email or password."
            )

        if not user.check_password(password):
            raise serializers.ValidationError(
                "Invalid email or password."
            )

        if not user.is_active:
            raise serializers.ValidationError(
                "Your account is inactive."
            )

        data['user'] = user

        return data

class VerifyLoginOTPSerializer(serializers.Serializer):

    email = serializers.EmailField()

    otp = serializers.CharField(
        min_length=6,
        max_length=6
    )
    
class ForgetPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()

class VerifyPasswordResetOTPSerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp = serializers.CharField(max_length=6)
    


class ResetPasswordSerializer(serializers.Serializer):
    reset_token = serializers.CharField()
    new_password = serializers.CharField(
        write_only=True,
        validators=[validate_password]
    )
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({
                "confirm_password": "Passwords do not match."
            })

        return attrs

class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        fields = [
            "id","profile","institution","degree","field_of_study","start_date","end_date","grade","description","created_at","updated_at",
        ]
        read_only_fields = ["id", "profile", "created_at", "updated_at"]


class ExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Experience
        fields = [
            "id",
            "profile",
            "company_name",
            "job_title",
            "employment_type",
            "location",
            "start_date",
            "end_date",
            "is_current",
            "description",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "profile", "created_at", "updated_at"]


class ProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", required=False)
    last_name = serializers.CharField(source="user.last_name", required=False)
    connections_count = serializers.SerializerMethodField()

    educations = EducationSerializer(many=True, read_only=True)
    experiences = ExperienceSerializer(many=True, read_only=True)
    posts = PostSerializer(many=True,read_only=True)
    
    class Meta:
        model = Profile
        fields = [
            "id","user_id","email","first_name","last_name","headline","bio","location","avatar","cover_photo","open_to_work","website_url","connections_count","educations","experiences",'posts'
        ]
        
    def get_connections_count(self, obj):
        return Connection.objects.filter(
            Q(sender=obj.user) | Q(receiver=obj.user),
            status="ACCEPTED"
        ).count()

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", None)
        if user_data:
            instance.user.first_name = user_data.get("first_name", instance.user.first_name)
            instance.user.last_name = user_data.get("last_name", instance.user.last_name)
            instance.user.save()

        return super().update(instance, validated_data)
    
class SearchSerializer(serializers.ModelSerializer):
    
    headline = serializers.CharField(source="profile.headline",read_only=True)

    location = serializers.CharField(source="profile.location",read_only=True)

    avatar = serializers.ImageField(source="profile.avatar",read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "first_name",
            "last_name",
            "headline",
            "location",
            "avatar"
        ]


class ConnectionSerializer(serializers.ModelSerializer):
    sender_email = serializers.ReadOnlyField(source="sender.email")
    receiver_email = serializers.ReadOnlyField(source="receiver.email")

    class Meta:
        model = Connection
        fields = ["id", "sender", "sender_email", "receiver", "receiver_email", "status", "created_at"]
        read_only_fields = ["id", "sender", "sender_email", "receiver_email", "status", "created_at"]

    def validate(self, attrs):
        user = self.context["request"].user
        receiver = attrs.get("receiver")

        if user == receiver:
            raise serializers.ValidationError("You cannot connect with yourself.")

        already_exists = Connection.objects.filter(
            Q(sender=user, receiver=receiver) | Q(sender=receiver, receiver=user)
        ).exists()

        if already_exists:
            raise serializers.ValidationError("Connection or pending request already exists.")

        return attrs

    def create(self, validated_data):
        validated_data["sender"] = self.context["request"].user
        return super().create(validated_data)


class ConnectionUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["ACCEPTED", "REJECTED"])


class NetworkUserSerializer(serializers.ModelSerializer):
    headline = serializers.CharField(source="profile.headline", read_only=True, default="")
    location = serializers.CharField(source="profile.location", read_only=True, default="")
    avatar = serializers.ImageField(source="profile.avatar", read_only=True, default=None)

    class Meta:
        model = User
        fields = [
            "id","first_name","last_name","email","headline","location","avatar",
        ]
