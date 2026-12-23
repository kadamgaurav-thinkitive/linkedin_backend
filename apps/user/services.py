import secrets
import hashlib

from django.core.cache import cache
from django.db import transaction, IntegrityError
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

    send_email_task(
        "LinkedIn - Email Verification",
        f"Your verification OTP is {otp}. Valid for 5 minutes.",
        email
    )

    return True

def resend_registration_otp(email):

    registration_data = cache.get(f"registration:{email}")
    if not registration_data:
        raise ValidationError(
            "Registration session expired. Please register again."
        )
    otp = generate_otp(email, "email_verification")

    send_email_task(
        "LinkedIn - Email Verification",
        f"Your verification OTP is {otp}. Valid for 5 minutes.",
        email
    )
    return True


def resend_login_otp(email):

    user = User.objects.filter(email=email).first()
    if not user:
        raise ValidationError("Invalid email.")
    if not user.is_active:
        raise ValidationError("Account is inactive.")
    if not user.is_email_verified:
        raise ValidationError("Please verify your email first.")

    otp = generate_otp(user, "login")
    
    send_email_task(
        "LinkedIn - Login OTP",
        f"Your login OTP is {otp}. Valid for 5 minutes.",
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
    if purpose == "password_reset" and not user.is_email_verified:
        raise ValidationError("Please verify your email first.")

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
    
    cache.delete(otp_key)
    cache.delete(attempt_key)

    if purpose == "email_verification":
        user.is_email_verified = True
        user.save(update_fields=["is_email_verified"])

    return user




def verify_registration_otp(email, otp_value):

    otp_key = get_otp_key(email, "email_verification")
    attempt_key = get_attempt_key(email, "email_verification")
    registration_key = f"registration:{email}"

    
    otp_hash = cache.get(otp_key)
    attempts = cache.get(attempt_key)
    registration_data = cache.get(registration_key)

    if not registration_data:
        raise ValidationError("Registration session expired or not found.")

    if otp_hash is None:
        raise ValidationError("OTP expired or not found.")

    if attempts is None or attempts >= MAX_ATTEMPTS:
        raise ValidationError("Maximum attempts exceeded.")

    # Verify OTP
    if not check_password(otp_value, otp_hash):
        cache.incr(attempt_key)
        raise ValidationError("Invalid OTP.")

    # Check whether user already exists
    if User.objects.filter(email=email).exists():
        raise ValidationError("User already registered.")

    try:
        with transaction.atomic():

            # Password is already hashed during registration
            password_hash = registration_data.pop("password")

            user = User(**registration_data)
            user.password = password_hash
            user.is_email_verified = True

            user.save()

    except IntegrityError:
        raise ValidationError("User already registered.")

    # Delete Redis data after successful registration
    cache.delete(otp_key)
    cache.delete(attempt_key)
    cache.delete(registration_key)

    return user


def send_login_otp(user_id):

    User = get_user_model()
    user = User.objects.get(id=user_id)

    otp = generate_otp(user, "login")

    send_email_task(
        "LinkedIn Login OTP",
        f"Your login OTP is {otp}. Valid for 5 minutes.",
        user.email
    )

    return "Login OTP sent successfully"



def send_password_reset_otp_task(email):

    user = User.objects.filter(
        email=email,
        is_active=True,
        is_email_verified=True
    ).first()

    if not user:
        return

    otp = generate_otp(user, "password_reset")

    send_email_task(
    "LinkedIn - Password Reset OTP",
    f"Your password reset OTP is {otp}. Valid for 5 minutes.",
        user.email
    )
    
RESET_TOKEN_EXPIRY = 600

def create_password_reset_token(user):

    token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    cache.set(
        f"password_reset:{token_hash}",
        user.pk,
        timeout=RESET_TOKEN_EXPIRY
    )

    return token

def verify_password_reset_token(token):

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    cache_key = f"password_reset:{token_hash}"

    user_id = cache.get(cache_key)

    if not user_id:
        raise ValidationError(
            "Invalid or expired password reset token."
        )

    user = User.objects.filter(
        id=user_id,
        is_active=True
    ).first()

    if not user:
        cache.delete(cache_key)
        raise ValidationError("Invalid reset token.")

    cache.delete(cache_key)

    return user