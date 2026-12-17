from celery import shared_task
import time
from django.core.mail import send_mail

@shared_task
def send_email_task(subject, message, recipient):

    send_mail(
        subject=subject,
        message=message,
        from_email=None,
        recipient_list=[recipient],
        fail_silently=False,
    )

    return f"Email successfully sent to {recipient}"


@shared_task
def send_welcome_email_task(email, first_name):

    send_mail(
        subject="Welcome to LinkedIn System",
        message=f"""
                Hello {first_name},
                LinkedIn India is a professional networking and job-search platform,
                (owned by Microsoft)used for building profiles,
                connecting with recruiters, and finding roles across India and globally.
                Your registration was successful.
                Please verify your email address to activate your account.

                Thank you,
                Linkdin team
                """,
        from_email=None,
        recipient_list=[email],
        fail_silently=False,
    )

    return f"Welcome email sent to {email}"

