from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema
from django.core.exceptions import ValidationError
from apps.user.serializers import RegisterSerializer,VerifyOTPSerializer,LoginSerializer,VerifyLoginOTPSerializer,ForgetPasswordSerializer,ResetPasswordSerializer
from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate, get_user_model
from .services import send_login_otp,send_password_reset_otp_task


User = get_user_model()


from .serializers import RegisterSerializer
from .services import send_registration_otp,verify_registration_otp


class RegisterView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"],
        summary="Register User",
        description="Register a user and send email verification OTP.",
        request=RegisterSerializer,)
    def post(self, request):

        serializer = RegisterSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        # Registration data (no user creation here)
        registration_data = serializer.validated_data

        
        send_registration_otp(
        email=registration_data["email"],
        registration_data=registration_data
            )

        return Response(
            {
                "message": "OTP sent successfully. Please verify your email.",
                "email": registration_data["email"]
            },
            status=status.HTTP_200_OK
        )

class VerifyRegistrationOTPView(APIView):

    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"],
        summary="Verify Registration OTP",
        description="Verify email OTP and create user account.",
        request=VerifyOTPSerializer
    )
    def post(self, request):

        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        otp = serializer.validated_data["otp"]

        try:
            user = verify_registration_otp(email, otp)

            return Response(
                {
                    "message": "Registration successful. Email verified.",
                    "email": user.email,
                    "is_email_verified": user.is_email_verified
                },
                status=status.HTTP_201_CREATED
            )

        except ValidationError as e:
            return Response(
                {"error": e.detail},
                status=status.HTTP_400_BAD_REQUEST
            )
class LoginAPIView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"],
        summary="Login User",
        request=LoginSerializer
    )
    def post(self, request):

        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        user = authenticate(
            request,
            **{
                User.USERNAME_FIELD: email,
                "password": password
            }
        )

        if not user:
            return Response(
                {"error": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.is_active:
            return Response(
                {"error": "Account is inactive."},
                status=status.HTTP_403_FORBIDDEN
            )

        if not user.is_email_verified:
            return Response(
                {"error": "Please verify your email first."},
                status=status.HTTP_403_FORBIDDEN
            )

        send_login_otp.delay(user.id)

        return Response(
            {
                "message": "Login OTP sent successfully.",
                "email": user.email,
                "next_step": "verify_login_otp"
            },
            status=status.HTTP_200_OK
        )

from rest_framework_simplejwt.tokens import RefreshToken
from .services import verify_user_otp


class VerifyLoginOTPView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"],
        summary="Verify Login OTP",
        request=VerifyLoginOTPSerializer
    )
    def post(self, request):

        serializer = VerifyLoginOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        otp = serializer.validated_data["otp"]

        user = verify_user_otp(
            email=email,
            otp_value=otp,
            purpose="login"
        )

        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "message": "Login successful.",
                "user": {
                    "id": user.id,
                    "email": user.email
                },
                "tokens": {
                    "refresh": str(refresh),
                    "access": str(refresh.access_token)
                }
            },
            status=status.HTTP_200_OK
        )
        

class ForgetPasswordAPIView(APIView):
    permission_classes = [AllowAny]
    @extend_schema(
            tags=["Authentication"],
            summary="Verify Login OTP",
            request=ForgetPasswordSerializer
        )
    def post(self,request):
        serializer = ForgetPasswordSerializer(data = request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        send_password_reset_otp_task.delay(email)
        return Response(
            {
                "message": (
                    "If an eligible account exists, "
                    "a password reset OTP will be sent."
                )
            },
            status=status.HTTP_200_OK
        )

class ResetPasswordAPIview(APIView):
    permission_classes = [AllowAny]
    @extend_schema(
            tags=["Authentication"],
            summary="Verify Login OTP",
            request=ResetPasswordSerializer
        )
    def post(self,request):
        serializer = ResetPasswordSerializer(data = request.data)
        serializer.is_valid(raise_exception=True)
        
        email = serializer.validated_data['email']
        otp = serializer.validated_data['otp']
        new_password = serializer.validated_data['new_password']
        
        user = verify_user_otp(
            email=email,
            otp_value=otp,
            purpose="password_reset"
        )
        
        user.set_password(new_password)
        user.save(update_fields=["password"])
        
        return Response(
            {"message":"Password reset successfully"},
            status=status.HTTP_200_OK
        )
        
        
        