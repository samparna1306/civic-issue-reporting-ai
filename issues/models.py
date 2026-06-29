
from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):

    ROLE_CHOICES = [
        ("citizen", "Citizen"),
        ("authority", "Authority"),
    ]
    bio = models.TextField(blank=True)
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    profile_picture = models.ImageField(
    upload_to="profile_pictures/",
    blank=True,
    null=True
)

    phone = models.CharField(max_length=15)

    locality = models.CharField(max_length=120, blank=True)

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="citizen"
    )

    points = models.IntegerField(default=0)

    email_notifications = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username


class Issue(models.Model):

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('verified', 'Verified'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('rejected', 'Rejected'),
    ]

    title = models.CharField(max_length=250)

    description = models.TextField()
    assigned_to = models.ForeignKey(
    UserProfile,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="assigned_issues"
)
    reporter = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name='reported_issues'
    )

    image = models.ImageField(
        upload_to='issues/images/',
        null=True,
        blank=True
    )

    location = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )
    is_duplicate = models.BooleanField(
    default=False
)

    duplicate_of = models.ForeignKey(
    "self",
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="duplicates"
)
    latitude = models.FloatField(
        null=True,
        blank=True
    )

    longitude = models.FloatField(
        null=True,
        blank=True
    )

    # AI Analysis Fields

    category = models.CharField(
        max_length=100,
        default='other'
    )

    severity = models.CharField(
        max_length=20,
        default='medium'
    )

    department = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    ai_summary = models.TextField(
        blank=True,
        null=True
    )

    priority_score = models.IntegerField(
        default=10
    )

    ai_verified = models.BooleanField(
        default=False
    )

    # Authority Workflow

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    verified_by = models.ForeignKey(
        UserProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_issues'
    )

    verified_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )
    @staticmethod
    def status_counts():
         return {
        "pending": Issue.objects.filter(status="pending").count(),
        "verified": Issue.objects.filter(status="verified").count(),
        "in_progress": Issue.objects.filter(status="in_progress").count(),
        "resolved": Issue.objects.filter(status="resolved").count(),
    }
    status_changed_by = models.ForeignKey(
    UserProfile,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="status_changes"
)
    def resolution_time_days(self):
     if self.status == "resolved":
         return (self.updated_at - self.created_at).days
     return None

    def __str__(self):
        return self.title
class AuthorityUpdate(models.Model):

    issue = models.ForeignKey(
        Issue,
        on_delete=models.CASCADE,
        related_name="updates"
    )

    authority = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        related_name="auth_updates"
    )

    message = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Update for {self.issue.title}"
class IssueHistory(models.Model):
    issue = models.ForeignKey(
        "Issue",
        on_delete=models.CASCADE,
        related_name="history"
    )

    old_status = models.CharField(max_length=20)
    new_status = models.CharField(max_length=20)

    changed_by = models.ForeignKey(
        UserProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.issue.title}: {self.old_status} → {self.new_status}"
class Upvote(models.Model):
    issue = models.ForeignKey(
        Issue,
        on_delete=models.CASCADE,
        related_name="upvotes"
    )

    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("issue", "user")

    def __str__(self):
        return f"{self.user} → {self.issue}"
class Comment(models.Model):
    issue = models.ForeignKey(
        Issue,
        on_delete=models.CASCADE,
        related_name="comments"
    )

    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE
    )

    comment = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.user.username} - {self.issue.title}"
class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")

    title = models.CharField(max_length=255)
    message = models.TextField()

    # optional link to issue
    issue = models.ForeignKey("Issue", on_delete=models.CASCADE, null=True, blank=True)

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title