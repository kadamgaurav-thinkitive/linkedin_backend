from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status,serializers
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework.permissions import AllowAny,IsAuthenticated
from drf_spectacular.utils import extend_schema,inline_serializer,OpenApiParameter
from django.core.exceptions import ValidationError

from apps.user.serializers import RegisterSerializer,VerifyOTPSerializer,LoginSerializer,VerifyLoginOTPSerializer,ForgetPasswordSerializer,ResetPasswordSerializer, ResendRegistrationLoginOtpSerializer,ProfileSerializer, EducationSerializer, ExperienceSerializer,ForgetPasswordSerializer,SearchSerializer, ConnectionSerializer, ConnectionUpdateSerializer,NetworkUserSerializer,VerifyPasswordResetOTPSerializer

from django.contrib.auth import get_user_model,authenticate
from .services import send_login_otp,send_password_reset_otp_task,send_registration_otp,verify_registration_otp,verify_user_otp,resend_registration_otp,resend_login_otp,create_password_reset_token,verify_password_reset_token
from django.db.models import Q
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from .models import Profile,Education,Experience,User,Connection
from django.shortcuts import get_object_or_404
from .pagination import NetworkPagination



from .serializers import ConnectionSerializer

User = get_user_model()

class RegisterView(APIView):
    
    throttle_scope = 'register'
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"],
        summary="Register User",
        description="Register a user and send email verification OTP.",
        request=RegisterSerializer,
        responses={
            200: inline_serializer(
                name="RegisterResponse",
                fields={
                    "message": serializers.CharField(),
                    "email": serializers.EmailField(),
                }
            )
        }
        )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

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

    throttle_scope = 'verify_otp'
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"],
        summary="Verify Registration OTP",
        description="Verify email OTP and create user account.",
        request=VerifyOTPSerializer,
        responses={
            201: inline_serializer(
                name="VerifyRegistrationOTPResponse",
                fields={
                    "message": serializers.CharField(),
                    "email": serializers.EmailField(),
                    "is_email_verified": serializers.BooleanField(),
                }
            )
        }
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
            
class ResendLoginOTPView(APIView):
    
    throttle_scope = 'resend_otp'
    authentication_classes = []
    permission_classes = [AllowAny]
    @extend_schema(
        tags=["Authentication"],
        summary="Resend Login OTP",
        request=ResendRegistrationLoginOtpSerializer,
        responses={
           200: inline_serializer(
            name="ResendLoginOTPResponse",
            fields={"message": serializers.CharField()}
           )
        }
    )
    def post(self, request):
        serializer = ResendRegistrationLoginOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]

        resend_login_otp(email)

        return Response(
            {"message": "Login OTP sent successfully."},
            status=status.HTTP_200_OK
        )
class ResendRegistrationOTPView(APIView):
    
    throttle_scope = 'resend_otp'
    authentication_classes = []
    permission_classes = [AllowAny]
    @extend_schema(
        tags=["Authentication"],
        summary="Resend Login OTP",
        request=ResendRegistrationLoginOtpSerializer,
        responses={
            200: inline_serializer(
                name="ResendRegistrationOTPResponse",
                fields={"message": serializers.CharField()}
            )
        }
    )
    def post(self, request):
        serializer = ResendRegistrationLoginOtpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]

        resend_registration_otp(email)

        return Response(
            {"message": "Login OTP sent successfully."},
            status=status.HTTP_200_OK
        )
class LoginAPIView(APIView):

    throttle_scope = 'login'
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"],
        summary="Login User",
        request=LoginSerializer,
        responses={
            200: inline_serializer(
                name="LoginStep1Response",
                fields={
                    "message": serializers.CharField(),
                    "email": serializers.EmailField(),
                    "next_step": serializers.CharField(),
                }
            )
        }
    )
    def post(self, request):

        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]
        user = authenticate(request,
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
        send_login_otp(user.id)

        return Response(
            {
                "message": "Login OTP sent successfully.",
                "email": user.email,
                "next_step": "verify_login_otp"
            },
            status=status.HTTP_200_OK
        )

class VerifyLoginOTPView(APIView):

    throttle_scope = 'verify_otp'
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"],
        summary="Verify Login OTP",
        request=VerifyLoginOTPSerializer,
        responses={
            200: inline_serializer(
                name="VerifyLoginOTPResponse",
                fields={
                    "message": serializers.CharField(),
                    "user": inline_serializer(
                        name="LoginUserDetail",
                        fields={
                            "id": serializers.IntegerField(),
                            "email": serializers.EmailField(),
                        }
                    ),
                    "tokens": inline_serializer(
                        name="JWTTokensDetail",
                        fields={
                            "refresh": serializers.CharField(),
                            "access": serializers.CharField(),
                        }
                    ),
                }
            )
        }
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
    
    throttle_scope = 'password_reset'
    permission_classes = [AllowAny]
    @extend_schema(
            tags=["Password"],
            summary="Forget Password APIView",
            request=ForgetPasswordSerializer,
            responses={
                200: inline_serializer(
                name="ForgetPasswordResponse",
                fields={"message": serializers.CharField()}
                )
            }
        )
    def post(self,request):
        serializer = ForgetPasswordSerializer(data = request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']
        send_password_reset_otp_task(email)
        return Response(
            {
                "message": (
                    "If an eligible account exists, "
                    "a password reset OTP will be sent."
                )
            },
            status=status.HTTP_200_OK
        )
        
class VerifyPasswordResetOTPAPIview(APIView):

    permission_classes = [AllowAny]
    throttle_scope = 'password_reset'
    @extend_schema(
                tags=["Password"],
                summary="Forget Password APIView",
                request=VerifyPasswordResetOTPSerializer,
                responses={
                    200: inline_serializer(
                    name="ForgetPasswordOTP Validation",
                    fields={"message": serializers.CharField()}
                    )
                }
            )
    def post(self, request):

        serializer = VerifyPasswordResetOTPSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        otp = serializer.validated_data['otp']

        user = verify_user_otp(
            email=email,
            otp_value=otp,
            purpose="password_reset"
        )

        # Generate a secure, short-lived, single-use reset token.
        reset_token = create_password_reset_token(user)

        return Response({
            "message": "OTP verified successfully.",
            "reset_token": reset_token
        }, status=status.HTTP_200_OK)

class ResetPasswordAPIview(APIView):

    permission_classes = [AllowAny]
    throttle_scope = 'password_reset'

    @extend_schema(
                tags=["Password"],
                summary="Forget Password APIView",
                request=ResetPasswordSerializer,
                responses={
                    200: inline_serializer(
                    name="Reset password",
                    fields={"message": serializers.CharField()}
                    )
                }
            )
    def post(self, request):

        serializer = ResetPasswordSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        reset_token = serializer.validated_data['reset_token']
        new_password = serializer.validated_data['new_password']

        user = verify_password_reset_token(reset_token)

        user.set_password(new_password)
        user.save(update_fields=["password"])

        # Invalidate token after successful password reset.

        return Response({
            "message": "Password reset successfully."
        }, status=status.HTTP_200_OK)
        
        
class RefreshTokenAPIView(APIView):

    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Authentication"],
        summary="Refresh Access Token",
        description="Generate a new access token using a valid refresh token.",
        request=TokenRefreshSerializer,
        responses={
            200: inline_serializer(
                name="TokenRefreshResponse",
                fields={
                    "access": serializers.CharField(),
                    "refresh": serializers.CharField(),
                }
            )
        }
        
    )
    def post(self, request):

        refresh_token = request.data.get("refresh")

        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            refresh = RefreshToken(refresh_token)

            data = {
                "access": str(refresh.access_token),
                "refresh":str(refresh)
            }

            return Response(data, status=status.HTTP_200_OK)

        except TokenError:
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_401_UNAUTHORIZED
            )
            
# To see the self Profile And Update
class MyProfileView(APIView):
    permission_classes=[IsAuthenticated]
    parser_classes=[MultiPartParser,FormParser,JSONParser]

    @extend_schema(
        tags=["User Profile"],
        summary="Get My Profile",
        responses={200: ProfileSerializer} 
    )
    def get(self,request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        serializer=ProfileSerializer(profile)
        return Response(serializer.data,status=status.HTTP_200_OK)
    
    @extend_schema(
                tags=["User Profile"],
                summary="Update My Profile APIView",
                request=ProfileSerializer,
                responses={200: ProfileSerializer}
                )
    def patch(self,request):
        profile,_=Profile.objects.get_or_create(user=request.user)
        serializer=ProfileSerializer(
            profile,
            data=request.data,
            partial=True
            )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data,status=status.HTTP_200_OK)

# To see the public profile
class PublicProfileView(APIView):
    permission_classes=[IsAuthenticated]

    @extend_schema(
        tags=["User Profile"],
        summary="Get Public Profile by User ID",
        responses={200: ProfileSerializer}
    )
    def get(self, request, user_id):
        profile = get_object_or_404(Profile, user_id=user_id)
        serializer=ProfileSerializer(profile)
        return Response(serializer.data, status=status.HTTP_200_OK)

# To see the education details and adding
class EducationView(APIView):
    permission_classes=[IsAuthenticated]

    @extend_schema(
        tags=["Education"],
        summary="List My Education Details",
        responses={200: EducationSerializer(many=True)}
    )
    def get(self,request):
        profile,_=Profile.objects.get_or_create(user=request.user)
        educations=profile.educations.all()
        serializer=EducationSerializer(educations,many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @extend_schema(
        tags=["Education"],
        summary="Add Education Detail API View",
        request=EducationSerializer,
        responses={201: EducationSerializer}
        )
    def post(self,request):
        profile,_=Profile.objects.get_or_create(user=request.user)
        serializer=EducationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(profile=profile)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    
    
# To search user from db
class UserSearchView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["User Profile"],
        summary="Search Users",
        parameters=[
            OpenApiParameter(
                name="search",
                description="Search by first name or last name",
                required=True,
                type=str
            )
        ],
        responses={200: SearchSerializer(many=True)}
    )

    def get(self, request):
        search_query = request.query_params.get("search", "").strip()
        if not search_query:
            return Response({
                "message": "Please provide a search query.",
                "results": []
            })

        users = User.objects.filter(
            Q(first_name__icontains=search_query) | Q(last_name__icontains=search_query)   
        ).exclude(    
            id=request.user.id    
        ).select_related("profile")

        serializer = SearchSerializer(users, many=True)

        return Response({
            "count": users.count(),
            "results": serializer.data
        })

# To edit or delete the education details
class EducationDetailView(APIView):
    permission_classes=[IsAuthenticated]
    
    @extend_schema(
            tags=["Education"],
            summary="Update the Education Details",
            request=EducationSerializer,
            responses={200: EducationSerializer}
            )
    def patch(self,request,pk):
        education=get_object_or_404(Education,pk=pk,profile__user=request.user)
        serializer=EducationSerializer(education,data=request.data,partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data,status=status.HTTP_200_OK)
    
    @extend_schema(
        tags=["Education"],
        summary="Delete the Education Details",
        responses={204: None}
    )
    def delete(self,request,pk):
        education=get_object_or_404(Education,pk=pk,profile__user=request.user)
        education.delete()
        return Response({
            "Message":"Education Deleted.."
        },status=status.HTTP_204_NO_CONTENT)

# To get experience and create 
class ExperienceView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Experience"],
        summary="List My Experience Details",
        responses={200: ExperienceSerializer(many=True)}
    )
    def get(self,request):
        profile,_=Profile.objects.get_or_create(user=request.user)
        experiences=profile.experiences.all()
        serializer=ExperienceSerializer(experiences,many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @extend_schema(
        tags=["Experience"],
        summary="Add the Experience Details",
        request=ExperienceSerializer,
        responses={201: ExperienceSerializer}
        )
    def post(self,request):
        profile,_=Profile.objects.get_or_create(user=request.user)
        serializer=ExperienceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(profile=profile)
        return Response(serializer.data,status=status.HTTP_201_CREATED)

# To edit and delete the Work 
class ExperienceDetailView(APIView):

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Experience"],
        summary="Update the Experience Details",
        request=ExperienceSerializer,
        responses={200: ExperienceSerializer}
        )
    def patch(self,request,pk):
        experience=get_object_or_404(Experience, pk=pk, profile__user=request.user)
        serializer=ExperienceSerializer(experience,data=request.data,partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    @extend_schema(
        tags=["Experience"],
        summary="Delete the EXperience details",
        responses={204: None}
        )
    def delete(self,request,pk):
        experience=get_object_or_404(Experience, pk=pk, profile__user=request.user)
        experience.delete()
        return Response({
            "Message":"Experience Deleted.."
        },status=status.HTTP_204_NO_CONTENT)




#Connection APIView

# List My Accepted Connections & Send Connection Request 
class ConnectionListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Connections"], 
        summary="List Accepted Connections",
        responses={200: ConnectionSerializer(many=True)}
        )
    def get(self, request):
        connections = Connection.objects.filter(
            Q(sender=request.user) | Q(receiver=request.user),
            status="ACCEPTED"
        )
        serializer = ConnectionSerializer(connections, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Connections"],
        summary="Send Connection Request",
        request=ConnectionSerializer,
        responses={201: ConnectionSerializer}
        )
    def post(self, request):
        serializer = ConnectionSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


# See Pending Requests Incoming & Sent
class PendingConnectionView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
       tags=["Connections"],
       summary="List Pending Requests",
       responses={
           200: inline_serializer(
               name="PendingConnectionsResponse",
               fields={
                   "incoming": ConnectionSerializer(many=True),
                   "outgoing": ConnectionSerializer(many=True),
               }
           )
       }
    )

    def get(self, request):
        incoming = Connection.objects.filter(receiver=request.user, status="PENDING")
        outgoing = Connection.objects.filter(sender=request.user, status="PENDING")

        return Response({
            "incoming": ConnectionSerializer(incoming, many=True).data,
            "outgoing": ConnectionSerializer(outgoing, many=True).data,
        }, status=status.HTTP_200_OK)


# Accept / Reject Request (PATCH) & Remove / Withdraw Connection (DELETE)
class ConnectionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Connections"],
        summary="Accept or Reject Request", 
        request=ConnectionUpdateSerializer,
        responses={200: ConnectionSerializer}
        )
    def patch(self, request, pk):
        connection = get_object_or_404(
            Connection,
            pk=pk,
            receiver=request.user,
            status="PENDING"
        )
        serializer = ConnectionUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        connection.status = serializer.validated_data["status"]
        connection.save(update_fields=["status", "updated_at"])

        return Response(ConnectionSerializer(connection).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Connections"], 
        summary="Remove Connection or Withdraw Request",
        responses={204: None}
        )
    def delete(self, request, pk):
        connection = get_object_or_404(
            Connection,
            Q(sender=request.user) | Q(receiver=request.user),
            pk=pk
        )
        connection.delete()
        return Response({"message": "Connection removed."}, status=status.HTTP_204_NO_CONTENT)




# See all registered users to connect with (My Network)
class NetworkPeopleView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Connections"],
        summary="List People to Connect With",
        responses={200: NetworkUserSerializer(many=True)}
    )
    def get(self, request):
        existing_connections = Connection.objects.filter(
            Q(sender=request.user) | Q(receiver=request.user),
            status__in=["PENDING", "ACCEPTED"]
        ).values_list("sender_id", "receiver_id")

        excluded_user_ids = {request.user.id}

        for sender_id, receiver_id in existing_connections:
            excluded_user_ids.add(sender_id)
            excluded_user_ids.add(receiver_id)

        users = User.objects.filter(
            is_active=True,
            is_email_verified=True
        ).exclude(
            id__in=excluded_user_ids
        ).select_related("profile").order_by("id")

        paginator = NetworkPagination()
        paginated_users = paginator.paginate_queryset(users, request)

        serializer = NetworkUserSerializer(
            paginated_users,
            many=True,
            context={"request": request}
        )

        return paginator.get_paginated_response(serializer.data)