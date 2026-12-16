from django.conf import settings
from django.db import models

class Connection(models.Model):
    STATUS_CHOICES=(
        ("PENDING","pending"),
        ("ACCEPTED","accepted"),
        ("REJECTED","rejected"),
    )

    sender=models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_connections",
    )
    receiver=models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="received_connection",
    )
    status=models.CharField(max_length=10,choices=STATUS_CHOICES,default="PENDING")
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        unique_together=("sender","receiver")

    def __str__():
        return f"{self.sender.email}->{self.receiver.email}({self.status})"
