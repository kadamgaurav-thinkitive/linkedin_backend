import secrets
from django.core.cache import cache
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password, check_password
from rest_framework.exceptions import ValidationError
from .tasks import send_email_task

User = get_user_model()

OTP_EXPIRY = 300
MAX_ATTEMPTS = 5


def get_otp_key(user_id, purpose):
    return f"otp:{purpose}:{user_id}"


def get_attempt_key(user_id, purpose):
    return f"otp_attempts:{purpose}:{user_id}"


def generate_otp(user, purpose):

    otp = f"{secrets.randbelow(1000000):06d}"

    identifier = user.pk if hasattr(user, "pk") else user

    otp_key = get_otp_key(identifier, purpose)
    attempt_key = get_attempt_key(identifier, purpose)

    cache.delete(otp_key)
    cache.delete(attempt_key)

    cache.set(
        otp_key,
        make_password(otp),
        timeout=OTP_EXPIRY
    )

    cache.set(
        attempt_key,
        0,
        timeout=OTP_EXPIRY
    )

    return otp

def send_registration_otp(email, registration_data):

    otp = generate_otp(email, "email_verification")

    registration_data = registration_data.copy()
    registration_data["password"] = make_password(
        registration_data["password"]
    )

    cache.set(
        f"registration:{email}",
        registration_data,
        timeout=OTP_EXPIRY
    )

    send_email_task.delay(
        "LinkedIn - Email Verification",
        f"Your verification OTP is {otp}. Valid for 5 minutes.",
        email
    )

    return True

def verify_user_otp(email, otp_value, purpose):

    user = User.objects.filter(email=email).first()

    if not user:
        raise ValidationError("Invalid email or OTP.")

    if not user.is_active:
        raise ValidationError("Account is inactive.")

    if purpose == "login" and not user.is_email_verified:
        raise ValidationError("Please verify your email first.")

    if purpose == "email_verification" and user.is_email_verified:
        raise ValidationError("Email is already verified.")
    
    if purpose == "password_reset":
        pass

    otp_key = get_otp_key(user.pk, purpose)
    attempt_key = get_attempt_key(user.pk, purpose)

    otp_hash = cache.get(otp_key)
    attempts = cache.get(attempt_key)

    if otp_hash is None:
        raise ValidationError("OTP expired or not found.")

    if attempts is None or attempts >= MAX_ATTEMPTS:
        raise ValidationError("Maximum attempts exceeded.")

    if not check_password(otp_value, otp_hash):

        cache.incr(attempt_key)

        raise ValidationError("Invalid OTP.")

    # OTP successfully verified
    cache.delete(otp_key)
    cache.delete(attempt_key)

    if purpose == "email_verification":
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified"])

    return user



def send_registration_otp(email, registration_data):

    otp = generate_otp(email, "email_verification")

    cache.set(
        f"registration:{email}",
        registration_data,
        timeout=300
    )

    message = f"""
Hello,

Welcome to LinkedIn!

Your email verification OTP is: {otp}

This OTP is valid for 5 minutes.

Please verify your email address to complete registration.

Regards,
LinkedIn Team
"""

    send_email_task.delay(
        "LinkedIn - Verify Your Email",
        message,
        email
    )

    return True
