from django.urls import path
from .views import  ( 
                RegisterView,VerifyRegistrationOTPView,
                LoginAPIView,VerifyLoginOTPView,
                ForgetPasswordAPIView,ResetPasswordAPIview,
                MyProfileView,PublicProfileView,
                EducationView, EducationDetailView,ExperienceView,
                ExperienceDetailView,UserSearchView,
                ConnectionListCreateView,PendingConnectionView, 
                ConnectionDetailView,ResendLoginOTPView,
<<<<<<< Updated upstream
                ResendRegistrationOTPView,RefreshTokenAPIView,NetworkPeopleView,
                VerifyPasswordResetOTPAPIview)
=======
                ResendRegistrationOTPView,RefreshTokenAPIView, )
>>>>>>> Stashed changes


urlpatterns = [
    path("auth/register/",RegisterView.as_view(), name="auth-register"),
    path("auth/verify-otp/", VerifyRegistrationOTPView.as_view(), name="auth-verify-otp"),
    path("auth/login/",LoginAPIView.as_view()),
    path("auth/login/verify-otp/",VerifyLoginOTPView.as_view()),
    path("auth/forgot_password/",ForgetPasswordAPIView.as_view()),
    path("auth/verify_otp_reset_password/",VerifyPasswordResetOTPAPIview.as_view()),
    path("auth/reset_password/",ResetPasswordAPIview.as_view()),
    path("auth/resend_login_otp/",ResendLoginOTPView.as_view()),
    path("auth/resend_registration_otp/",ResendRegistrationOTPView.as_view()),
    path("auth/token/refresh/", RefreshTokenAPIView.as_view(), name="token-refresh"),

    path("user/profile/", MyProfileView.as_view(), name="my-profile"),
    path("users/<int:user_id>/", PublicProfileView.as_view(), name="public-profile"),
    path("users/search/",UserSearchView.as_view(),name='User_search'),

    path("user/profile/educations/", EducationView.as_view(), name="education-list-create"),
    path("user/profile/educations/<int:pk>/", EducationDetailView.as_view(), name="education-detail"),

    path("user/profile/experiences/", ExperienceView.as_view(), name="experience-list-create"),
    path("user/profile/experiences/<int:pk>/", ExperienceDetailView.as_view(), name="experience-detail"),

    path("connections/", ConnectionListCreateView.as_view(), name="connections-list-create"),
    path("connections/pending/", PendingConnectionView.as_view(), name="connections-pending"),
    path("connections/<int:pk>/", ConnectionDetailView.as_view(), name="connection-detail"),
     
     


    path("connections/network/", NetworkPeopleView.as_view(), name="connections-network"),



]
