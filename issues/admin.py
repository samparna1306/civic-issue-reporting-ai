from django.contrib import admin
from .models import UserProfile, Issue

admin.site.register(UserProfile)
admin.site.register(Issue)