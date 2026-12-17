from django.urls import path
from .views import RegisterView, LoginAPIView, VerifyOTPView
urlpatterns = [
    path("auth/register/",RegisterView.as_view(), name="auth-register"),
    path('auth/login/', LoginAPIView.as_view(), name="auth-login"),
    path("auth/verify-otp/", VerifyOTPView.as_view(), name="auth-verify-otp"),
    # path("auth/token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
]
