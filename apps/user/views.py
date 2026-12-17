from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from .serializers import RegisterSerializer,LoginSerializer, VerifyOTPSerializer
from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken

from .services import send_registration_otp, send_login_otp, verify_user_otp
User = get_user_model()


class RegisterView(APIView):

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Registration data (no user creation here)
        registration_data = serializer.validated_data
        # Service handles OTP generation, Redis storage and email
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

class LoginAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]

        if not user.is_email_verified:
            return Response(
                {"error": "Please verify your email before logging in."},
                status=status.HTTP_403_FORBIDDEN,
            )

        send_login_otp(user)
        return Response(
            {"message": "Login credentials verified. OTP sent to your email."},
            status=status.HTTP_200_OK,
        )

class VerifyOTPView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        purpose = serializer.validated_data["purpose"]
        user = verify_user_otp(
            email=serializer.validated_data["email"],
            otp_value=serializer.validated_data["otp"],
            purpose=purpose,
        )
        if purpose == "email_verification":
            return Response(
                {
                    "message": "Email verified successfully. Please proceed to login.",
                },
                status=status.HTTP_200_OK,
            )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "message": "Login successful.",
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_200_OK,
        )
