from .tasks import send_email_task
from .services import generate_otp
from celery import shared_task

@shared_task
def send_login_otp(user):

    otp = generate_otp(user, "login")

    send_email_task.delay(
        "Your Linkdin Login OTP",
        f"Your OTP is {otp}. It is valid for 5 minutes.",
        user.email
    )

    return "OTP email queued successfully"




def send_password_reset_otp(user):

    otp = generate_otp(user, "password_reset")

    send_email_task.delay(
        "Linkdin Password Reset OTP",
        f"""
Hello {user.first_name},

Your password reset OTP is: {otp}

This OTP is valid for 5 minutes.

If you did not request this, please ignore this email.
        """,
        user.email
    )

    return True
