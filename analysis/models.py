from django.db import models
from django.contrib.auth.models import User

class Submission(models.Model):
    FIELD_CHOICES = [
        ("web", "Web"),
        ("mobile", "Mobile"),
        ("data", "Data"),
        ("ml", "ML"),
        ("game", "Game"),
        ("devops", "DevOps"),
        ("other", "Other"),
    ]

    field = models.CharField(max_length=20, choices=FIELD_CHOICES)
    github_url = models.URLField()
    is_private = models.BooleanField(default=False)
    github_token = models.CharField(max_length=255, blank=True, null=True)

    status = models.CharField(
        max_length=20,
        choices=[
            ("queued", "Queued"),
            ("processing", "Processing"),
            ("done", "Done"),
            ("failed", "Failed"),
        ],
        default="queued",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.field} | {self.github_url}"
    


class Analysis(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="analyses")
    repo_url = models.URLField()
    field = models.CharField(max_length=50)
    score = models.IntegerField()
    summary = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.repo_url} ({self.score})"