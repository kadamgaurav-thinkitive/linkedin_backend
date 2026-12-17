import secrets
from django.core.cache import cache
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password, check_password
from rest_framework.exceptions import ValidationError
from .tasks import send_email_task

User = get_user_model()

OTP_EXPIRY = 300
MAX_ATTEMPTS = 5

def get_otp_key(identifier, purpose):
    return f"otp:{purpose}:{identifier}"

def get_attempt_key(identifier, purpose):
    return f"otp_attempts:{purpose}:{identifier}"

def generate_otp(identifier, purpose):
    otp = f"{secrets.randbelow(1000000):06d}"
    otp_key = get_otp_key(identifier, purpose)
    attempt_key = get_attempt_key(identifier, purpose)

    cache.set(otp_key, make_password(otp), timeout=OTP_EXPIRY)
    cache.set(attempt_key, 0, timeout=OTP_EXPIRY)
    return otp

def send_registration_otp(email, registration_data):
    otp = generate_otp(email, "email_verification")

    data_to_cache = registration_data.copy()
    data_to_cache["password"] = make_password(data_to_cache["password"])
    cache.set(f"registration:{email}", data_to_cache, timeout=OTP_EXPIRY)

    send_email_task.delay(
        "LinkedIn - Verify Your Email",
        f"Your email verification OTP is: {otp}. Valid for 5 minutes.",
        email,
    )

def send_login_otp(user):
    otp = generate_otp(user.pk, "login")
    send_email_task.delay(
        "LinkedIn - Login OTP",
        f"Your login OTP is: {otp}. Valid for 5 minutes.",
        user.email,
    )

def verify_user_otp(email, otp_value, purpose):
    # Verify Registration OTP & Create User in DB
    if purpose == "email_verification":
        identifier = email
        reg_data = cache.get(f"registration:{email}")
        if not reg_data:
            raise ValidationError("Registration session expired. Please register again.")
    # Verify Login OTP for Existing User
    else:
        user = User.objects.filter(email=email).first()
        if not user or not user.is_active:
            raise ValidationError("Invalid email or inactive account.")
        if not user.is_email_verified:
            raise ValidationError("Please verify your email first.")
        identifier = user.pk

    otp_key = get_otp_key(identifier, purpose)
    attempt_key = get_attempt_key(identifier, purpose)

    otp_hash = cache.get(otp_key)
    attempts = cache.get(attempt_key)

    if otp_hash is None:
        raise ValidationError("OTP expired or not found.")

    if attempts is None or attempts >= MAX_ATTEMPTS:
        raise ValidationError("Maximum OTP attempts exceeded.")

    if not check_password(otp_value, otp_hash):
        cache.incr(attempt_key)
        raise ValidationError("Invalid OTP.")

    # Clear OTP keys from Redis
    cache.delete(otp_key)
    cache.delete(attempt_key)

    if purpose == "email_verification":
        user = User.objects.create(
            email=reg_data["email"],
            password=reg_data["password"],  
            is_email_verified=True,
        )
        cache.delete(f"registration:{email}")

    return user
