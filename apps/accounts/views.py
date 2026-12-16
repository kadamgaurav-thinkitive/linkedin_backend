from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny

from apps.accounts.serializers import RegisterSerializer
# from apps.accounts.services.otp_service import send_email_verification_otp


# Create your views here.
from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()


from .serializers import RegisterSerializer
from .services import send_registration_otp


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


