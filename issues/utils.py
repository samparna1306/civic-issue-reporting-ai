from .models import Notification
from django.utils import timezone
from datetime import timedelta


def auto_route_department(category):

    mapping = {
        "pothole": "PWD",
        "road_damage": "PWD",
        "garbage": "municipality",
        "illegal_dumping": "municipality",
        "water": "water_board",
        "water_leakage": "water_board"
    }

    return mapping.get(category, "general")


def needs_escalation(issue):

    if issue.status == "resolved":
        return False

    if issue.severity == "high":

        if issue.created_at < timezone.now() - timedelta(hours=48):
            return True

    return False


def detect_spam(reporter):
    # simple fraud detection
    return reporter.reported_issues.count() > 20
def create_notification(user, title, message, issue=None):
    Notification.objects.create(
        user=user,
        title=title,
        message=message,
        issue=issue
    )