from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.contrib.auth.models import User
from .models import UserProfile, Issue, AuthorityUpdate
from .models import IssueHistory
from .forms import SignupForm, LoginForm, IssueForm, AuthorityUpdateForm
from django.db.models import Count
from .utils import create_notification
from .forms import ProfileForm, CommentForm
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
ALLOWED_TRANSITIONS = {
    "pending": ["verified"],
    "verified": ["in_progress"],
    "in_progress": ["resolved"]
}

import json
from django.db.models import Q
from .models import Comment, Upvote
from datetime import datetime
@login_required
def community_home(request):

    issues = Issue.objects.exclude(
        reporter=request.user.profile
    ).order_by("-created_at")

    search = request.GET.get("search")
    category = request.GET.get("category")
    locality = request.GET.get("locality")
    year = request.GET.get("year")
    status = request.GET.get("status")

    if search:
        issues = issues.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search)
        )

    if category:
        issues = issues.filter(category=category)

    if locality:
        issues = issues.filter(reporter__locality__icontains=locality)

    if status:
        issues = issues.filter(status=status)

    if year:
        issues = issues.filter(created_at__year=year)

    return render(request, "home_feed.html", {
    "issues": issues,
    "categories": Issue.objects.values_list("category", flat=True).distinct(),
    "localities": UserProfile.objects.values_list("locality", flat=True).distinct(),
})
@login_required
def public_profile(request, profile_id):

    profile = get_object_or_404(
        UserProfile,
        id=profile_id
    )

    issues = Issue.objects.filter(
    reporter=profile
).order_by("-created_at")

    return render(request,"public_profile.html",{

        "profile":profile,
        "issues":issues

    })
@login_required
def add_comment(request, issue_id):

    issue = get_object_or_404(
        Issue,
        id=issue_id
    )

    if request.method=="POST":

        form = CommentForm(request.POST)

        if form.is_valid():

            comment = form.save(commit=False)

            comment.issue = issue

            comment.user = request.user.profile

            comment.save()

            create_notification(

                issue.reporter.user,

                "New Comment",

                f"{request.user.username} commented on your issue.",

                issue

            )

    return redirect("issue_detail",issue.id)
@login_required
def delete_comment(request,comment_id):

    comment = get_object_or_404(

        Comment,

        id=comment_id,

        user=request.user.profile

    )

    issue_id = comment.issue.id

    comment.delete()

    return redirect("issue_detail",issue_id)
from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Issue, Upvote

@login_required
def upvote_issue(request, issue_id):

    issue = get_object_or_404(Issue, id=issue_id)

    # 🔥 Only allow POST requests
    if request.method != "POST":
        return redirect("issue_detail", issue_id=issue.id)

    # 🔥 Locality restriction
    if request.user.profile.locality != issue.reporter.locality:
        messages.error(request, "You can only upvote issues from your locality.")
        return redirect("issue_detail", issue_id=issue.id)

    # 🔥 Create or get upvote
    upvote, created = Upvote.objects.get_or_create(
        issue=issue,
        user=request.user.profile
    )

    if created:
        try:
            create_notification(
                user=issue.reporter.user,
                title="New Upvote",
                message=f"{request.user.username} upvoted your issue.",
                issue=issue
            )
        except Exception as e:
            print("Notification error:", e)

    # 🔥 ALWAYS redirect back to issue page (correct URL param)
    return redirect("issue_detail", issue_id=issue.id)
@login_required
def assign_issue(request, issue_id, user_id):

    issue = get_object_or_404(Issue, id=issue_id)
    user = get_object_or_404(UserProfile, id=user_id)

    if request.user.profile.role != "authority":
        return redirect("home")

    issue.assigned_to = user
    issue.save()

    return redirect("authority_dashboard")
import json
from django.shortcuts import render
from .models import Issue
from django.utils import timezone
from datetime import timedelta


def issue_map(request):

    # -------------------------
    # FILTER: time range
    # -------------------------
    range_days = request.GET.get("range", "30")

    try:
        range_days = int(range_days)
    except:
        range_days = 30

    start_date = timezone.now() - timedelta(days=range_days)

    issues = Issue.objects.exclude(
        latitude__isnull=True
    ).exclude(
        longitude__isnull=True
    ).filter(
        created_at__gte=start_date
    )

    # -------------------------
    # CATEGORY FILTER (department layer)
    # -------------------------
    dept = request.GET.get("dept")
    if dept:
        issues = issues.filter(category=dept)

    issue_data = []

    for i in issues:

        # -------------------------
        # SIMPLE AI HOTSPOT SCORE
        # -------------------------
        ai_score = (
            (i.priority_score or 0) +
            (50 if i.status == "pending" else 20 if i.status == "verified" else 10)
        )

        issue_data.append({
            "id": i.id,
            "lat": float(i.latitude),
            "lng": float(i.longitude),
            "title": i.title,
            "status": i.status,
            "category": i.category,
            "priority": i.priority_score,
            "ai_score": ai_score
        })

    return render(request, "issue_map.html", {
        "issues_json": json.dumps(issue_data),
        "range_days": range_days,
        "dept": dept
    })
def leaderboard(request):

    users = UserProfile.objects.filter(
        role="citizen"
    ).order_by("-points")[:20]


    return render(
        request,
        "leaderboard.html",
        {
            "users": users
        }
    )

def home(request):
    return render(request, "home.html")
@login_required
def add_authority_update(request, issue_id):

    issue = get_object_or_404(Issue, id=issue_id)

    if request.method == "POST":
        form = AuthorityUpdateForm(request.POST)

        if form.is_valid():
            update = form.save(commit=False)
            update.issue = issue
            update.authority = request.user.profile
            update.save()

            return redirect("authority_dashboard")

    else:
        form = AuthorityUpdateForm()

    return render(request, "add_update.html", {
        "form": form,
        "issue": issue
    })
@login_required
def delete_issue(request, issue_id):

    issue = get_object_or_404(
        Issue,
        id=issue_id,
        reporter=request.user.profile
    )

    # Prevent deletion once authority has started processing
    if issue.status != "pending":
        return redirect("citizen_dashboard")

    if request.method == "POST":
        issue.delete()
        return redirect("citizen_dashboard")

    return render(
        request,
        "delete_issue.html",
        {"issue": issue}
    )


from django.contrib import messages
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

def signup_view(request):

    if request.method == "POST":

        form = SignupForm(request.POST)

        if form.is_valid():

            email = form.cleaned_data["email"]
            phone = form.cleaned_data["phone"]
            password = form.cleaned_data["password"]

            # ------------------------
            # CHECK DUPLICATES
            # ------------------------
            if User.objects.filter(email=email).exists():
                messages.error(request, "Email already exists. Please login.")
                return redirect("login")

            if UserProfile.objects.filter(phone=phone).exists():
                messages.error(request, "Phone already registered.")
                return redirect("login")

            # ------------------------
            # PASSWORD VALIDATION
            # ------------------------
            try:
                validate_password(password)
            except ValidationError as e:
                messages.error(request, e.messages[0])
                return redirect("signup")

            # ------------------------
            # CREATE USER
            # ------------------------
            user = form.save(commit=False)
            user.set_password(password)
            user.save()

            UserProfile.objects.create(
    user=user,
    role=form.cleaned_data["role"],
    phone=phone,
    locality=form.cleaned_data["locality"]
)

            # AUTO LOGIN AFTER SIGNUP
            login(request, user)

            if user.profile.role == "authority":
                return redirect("authority_dashboard")

            return redirect("community_home")

    else:
        form = SignupForm()

    return render(request, "signup.html", {"form": form})
from django.contrib import messages
from django.contrib.auth import authenticate

def login_view(request):

    if request.method == "POST":

        form = LoginForm(request, data=request.POST)

        if form.is_valid():

            user = form.get_user()
            login(request, user)

            if user.profile.role == "authority":
                return redirect("authority_dashboard")

            return redirect("community_home")

        else:
            # INVALID LOGIN ATTEMPT
            username = request.POST.get("username")
            password = request.POST.get("password")

            user_exists = User.objects.filter(username=username).exists()

            if not user_exists:
                messages.error(request, "User not found. Please sign up first.")
                return redirect("signup")

            messages.error(request, "Invalid password. Try again.")
            return render(request, "login.html", {"form": form})

    else:
        form = LoginForm()

    return render(request, "login.html", {"form": form})

def logout_view(request):

    logout(request)

    return redirect("home")


from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Issue

@login_required
def citizen_dashboard(request):

    my_issues = Issue.objects.filter(
        reporter=request.user.profile
    ).order_by("-created_at")

    resolved_count = my_issues.filter(
        status="resolved"
    ).count()

    pending_count = my_issues.filter(
        status="pending"
    ).count()

    verified_count = my_issues.filter(
        status="verified"
    ).count()

    in_progress_count = my_issues.filter(
        status="in_progress"
    ).count()

    return render(
        request,
        "citizen_dashboard.html",
        {
            "issues": my_issues,
            "resolved_count": resolved_count,
            "pending_count": pending_count,
            "verified_count": verified_count,
            "in_progress_count": in_progress_count,
        }
    )

@login_required
def authority_dashboard(request):

    issues = Issue.objects.all().order_by("-priority_score", "-created_at")

    # -------------------------
    # SEARCH
    # -------------------------
    query = request.GET.get("q")
    if query:
        issues = issues.filter(title__icontains=query)

    # -------------------------
    # FILTERS
    # -------------------------
    category = request.GET.get("category")
    severity = request.GET.get("severity")
    status_filter = request.GET.get("status")
    location = request.GET.get("location")

    if category:
        issues = issues.filter(category=category)

    if severity:
        issues = issues.filter(severity=severity)

    if status_filter:
        issues = issues.filter(status=status_filter)

    if location:
        issues = issues.filter(location__icontains=location)

    # -------------------------
    # STATS (GLOBAL - NOT FILTERED)
    # -------------------------
    total_count = Issue.objects.count()
    pending_count = Issue.objects.filter(status="pending").count()
    verified_count = Issue.objects.filter(status="verified").count()
    in_progress_count = Issue.objects.filter(status="in_progress").count()
    resolved_count = Issue.objects.filter(status="resolved").count()
    dept_stats = Issue.objects.exclude(
    department__isnull=True
).exclude(
    department=""
).values("department").annotate(
    total=Count("id")
)
    return render(request, "authority_dashboard.html", {

        "issues": issues,

        # stats
        "total_count": total_count,
        "pending_count": pending_count,
        "verified_count": verified_count,
        "in_progress_count": in_progress_count,
        "resolved_count": resolved_count,

        # filters (optional UI state)
        "status_filter": status_filter,
        "query": query,
        "category": category,
        "severity": severity,
        "location": location,
        "dept_stats": dept_stats
    })
@login_required
def bulk_update(request):

    if request.method == "POST":

        ids = request.POST.getlist("issue_ids")
        action = request.POST.get("action")

        issues = Issue.objects.filter(id__in=ids)

        if action == "resolve":
            issues.update(status="resolved")

        if action == "in_progress":
            issues.update(status="in_progress")

        return redirect("authority_dashboard")
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .forms import IssueForm
from .models import Issue

from .services.gemini_service import (
    analyze_civic_image_with_ai,
    analyze_issue_with_ai,
    check_duplicate_issue
)

from .utils import auto_route_department


@login_required
def create_issue(request):

    if request.method == "POST":

        form = IssueForm(request.POST, request.FILES)

        if form.is_valid():

            issue = form.save(commit=False)
            issue.reporter = request.user.profile

            # =========================
            # 1. AI ANALYSIS
            # =========================
            try:
                if issue.image:
                    ai_data = analyze_civic_image_with_ai(
                        issue.image,
                        issue.description
                    )
                else:
                    ai_data = analyze_issue_with_ai(issue.description)

            except Exception:
                ai_data = {
                    "category": "other",
                    "severity": "medium",
                    "department": "other",
                    "ai_summary": issue.description,
                    "priority_score": 50
                }

            issue.category = ai_data.get("category", "other")
            issue.severity = ai_data.get("severity", "medium")

            issue.department = auto_route_department(issue.category)

            issue.ai_summary = ai_data.get("ai_summary", "")
            issue.priority_score = ai_data.get("priority_score", 50)

            # =========================
            # 2. DUPLICATE DETECTION
            # =========================
            existing_issues = Issue.objects.filter(
                status__in=["pending", "verified", "in_progress"]
            ).order_by("-created_at")[:100]

            similar_issue = Issue.objects.filter(
                title__icontains=issue.title
            ).first()

            if similar_issue:
                issue.is_duplicate = True
                issue.duplicate_of = similar_issue

            else:
                try:
                    duplicate_result = check_duplicate_issue(
                        issue,
                        existing_issues
                    )

                    if duplicate_result.get("is_duplicate"):
                        duplicate_id = duplicate_result.get("duplicate_issue_id")

                        original_issue = Issue.objects.filter(
                            id=duplicate_id
                        ).first()

                        if original_issue:
                            issue.is_duplicate = True
                            issue.duplicate_of = original_issue

                except Exception:
                    pass

            # =========================
            # 3. LOCATION
            # =========================
            try:
                lat = request.POST.get("latitude")
                lng = request.POST.get("longitude")

                issue.latitude = float(lat) if lat else None
                issue.longitude = float(lng) if lng else None

            except Exception:
                issue.latitude = None
                issue.longitude = None

            # =========================
            # 4. SAVE
            # =========================
            issue.save()

            # =========================
            # 5. POINTS
            # =========================
            profile = request.user.profile
            profile.points += 10
            profile.save()

            return redirect("citizen_dashboard")

    else:
        form = IssueForm()

    return render(request, "create_issue.html", {"form": form})
@login_required
def issue_list(request):

    issues = Issue.objects.all().order_by("-created_at")

    return render(request,"issue_list.html",{

        "issues":issues

    })
from django.db import transaction
@login_required
def update_issue_status(request, issue_id, status):

    issue = get_object_or_404(Issue, id=issue_id)
    profile = request.user.profile

    # authority only check
    if profile.role != "authority":
        return redirect("home")

    old_status = issue.status

    # BLOCK INVALID TRANSITIONS
    if status not in ALLOWED_TRANSITIONS.get(old_status, []):
        return redirect("authority_dashboard")

    # =========================
    # ATOMIC TRANSACTION BLOCK
    # =========================
    with transaction.atomic():

        # 1. update issue
        issue.status = status
        issue.save()

        # 2. history log (transaction record)
        IssueHistory.objects.create(
            issue=issue,
            old_status=old_status,
            new_status=status,
            changed_by=profile
        )

        # 3. reward logic
        if status == "resolved" and old_status != "resolved":
            issue.reporter.points += 20
            issue.reporter.save()

        # 4. notifications
        if status == "verified":
            create_notification(
                user=issue.reporter.user,
                title="Issue Verified",
                message=f"Your issue '{issue.title}' has been verified.",
                issue=issue
            )

        elif status == "in_progress":
            create_notification(
                user=issue.reporter.user,
                title="Work Started",
                message=f"Work has started on '{issue.title}'.",
                issue=issue
            )

        elif status == "resolved":
            create_notification(
                user=issue.reporter.user,
                title="Issue Resolved",
                message=f"Your issue '{issue.title}' has been resolved.",
                issue=issue
            )

    return redirect("authority_dashboard")
@login_required
def issue_detail(request, issue_id):

    issue = get_object_or_404(Issue, id=issue_id)

    return render(request,"issue_detail.html",{

    "issue":issue,

    "comments":issue.comments.all().order_by("-created_at"),

    "comment_form":CommentForm(),

    "upvotes":issue.upvotes.count()

})
@login_required
def profile_view(request):
    return render(request, "profile.html", {
        "profile": request.user.profile
    })
@login_required
def edit_profile(request):

    profile = request.user.profile

    if request.method == "POST":
        form = ProfileForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect("profile")

    else:
        form = ProfileForm(instance=profile)

    return render(request, "edit_profile.html", {
        "form": form
    })
@login_required
def change_password(request):

    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)

        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, "Password changed successfully.")
            return redirect("profile")

    else:
        form = PasswordChangeForm(request.user)

    return render(request, "change_password.html", {
        "form": form
    })