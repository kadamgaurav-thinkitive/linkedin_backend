from django.urls import path
from .views import RegisterView,VerifyRegistrationOTPView,LoginAPIView,VerifyLoginOTPView,ForgetPasswordAPIView,ResetPasswordAPIview
urlpatterns = [
    path("auth/register/",RegisterView.as_view(), name="auth-register"),
    path("auth/verify-otp/", VerifyRegistrationOTPView.as_view(), name="auth-verify-otp"),
    path("auth/login/",LoginAPIView.as_view()),
    path("auth/login/verify-otp",VerifyLoginOTPView.as_view()),
    path("auth/forgot_password/",ForgetPasswordAPIView.as_view()),
    path("auth/reset_password/",ResetPasswordAPIview.as_view())
    # path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
]
