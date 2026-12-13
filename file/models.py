from django.db import models
from django.conf import settings
from pathlib import Path
# Create your models here.

#
# class Filestatus(models.TextChoices):
#     Pending = "Pending"
#     Processing = "Processing"
#     Done = "Done"
#     Failed = "Failed"


class UpdateFile(models.Model):
    class Status(models.TextChoices):
        Pending = "Pending"
        Processing = "Processing"
        Done = "Done"
        Failed = "Failed"

    file = models.FileField(upload_to="uploads/%Y/%m/%d/")
    orginal_name = models.CharField(max_length=100, blank=True)
    status = models.CharField(
        max_length=100,
        choices=Status.choices,
        default=Status.Pending,
    )
    raw_lines = models.JSONField(default=list, blank=True)
    columns = models.JSONField(default=dict, blank=True)
    rows = models.JSONField(default=dict, blank=True)
    error_messages = models.TextField(blank=True, default="")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="files",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if self.file and not self.orginal_name:
            self.orginal_name = Path(self.file.name).name[:256]
        super().save(*args, **kwargs)

    def mark_processed(self):
        # self.status = UpdateFile.Status.Pending
        self.status = self.Status.Pending
        self.error_messages = ""
        self.save(update_fields=["status", "error_messages"])

    def mark_done(self, columns: list, rows: list, raw_lines: list | None = None):
        self.status = self.Status.Done
        self.columns = columns
        self.rows = rows
        if raw_lines is not None:
            self.raw_lines = raw_lines
        self.error_messages = ""
        self.save(update_fields=["status", "columns", "rows", "raw_lines", "error_message"])

    def mark_error(self, message: str):
        self.status = self.Status.Error
        self.error_messages = message
        self.save(update_fields=["status", "error_message"])

    def __str__(self):
        return f"{self.orginal_name}"
