from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # ---------------- HOME ----------------
    path("", views.home, name="home"),

    # ---------------- AUTH ----------------
    path("signup/", views.signup_view, name="signup"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # ---------------- DASHBOARDS ----------------
    path("citizen/", views.citizen_dashboard, name="citizen_dashboard"),
    path("authority/", views.authority_dashboard, name="authority_dashboard"),

    # ---------------- COMMUNITY & FEED ----------------
    path("community/", views.community_home, name="community_home"),
    path("issues/", views.issue_list, name="issue_list"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
    path("map/", views.issue_map, name="issue_map"),

    # ---------------- PROFILE MANAGEMENT ----------------
    path("profile/", views.profile_view, name="profile"),
    path("profile/edit/", views.edit_profile, name="edit_profile"),
    path("profile/change-password/", views.change_password, name="change_password"),
    path("profile/<int:profile_id>/", views.public_profile, name="public_profile"),

    # ---------------- ISSUE CORE ACTIONS ----------------
    path("issue/create/", views.create_issue, name="create_issue"),
    path("issue/bulk/", views.bulk_update, name="bulk_update"),
    path("issue/<int:issue_id>/", views.issue_detail, name="issue_detail"),
    path("issue/delete/<int:issue_id>/", views.delete_issue, name="delete_issue"),
    path("issue/<int:issue_id>/assign/<int:user_id>/", views.assign_issue, name="assign_issue"),
    path("issue/<int:issue_id>/update/", views.add_authority_update, name="add_update"),

    # ---------------- INTERACTIONS (VOTES & COMMENTS) ----------------
    # Placed explicitly above general string wildcards to avoid evaluation interception errors
    path("issue/<int:issue_id>/upvote/", views.upvote_issue, name="upvote_issue"),
    path("issue/<int:issue_id>/comment/", views.add_comment, name="add_comment"),
    path("comment/<int:comment_id>/delete/", views.delete_comment, name="delete_comment"),

    # ---------------- WORKFLOW CONTROL ----------------
    # ✅ FIX: Added distinct '/status/' separator path prefix so string args never conflict with action names
    path(
        "issue/<int:issue_id>/status/<str:status>/",
        views.update_issue_status,
        name="update_issue_status"
    ),

    # ---------------- PASSWORD RESET SYSTEM ----------------
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(template_name="password_reset.html"),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(template_name="password_reset_done.html"),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(template_name="password_reset_confirm.html"),
        name="password_reset_confirm",
    ),
    path(
        "reset/done/",
        auth_views.PasswordResetCompleteView.as_view(template_name="password_reset_complete.html"),
        name="password_reset_complete",
    ),
]
