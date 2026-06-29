from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from .models import (
    Issue,
    AuthorityUpdate,
    UserProfile,
    Comment,
)

class AuthorityUpdateForm(forms.ModelForm):

    class Meta:
        model = AuthorityUpdate
        fields = ["message"]

    def clean_message(self):
        message = self.cleaned_data.get("message")
        if len(message.strip()) < 5:
            raise forms.ValidationError("Update message is too short.")
        return message

class SignupForm(forms.ModelForm):

    password = forms.CharField(
        widget=forms.PasswordInput()
    )

    ROLE_CHOICES = [
        ('citizen', 'Citizen'),
        ('authority', 'Authority'),
    ]

    role = forms.ChoiceField(
        choices=ROLE_CHOICES
    )

    phone = forms.CharField(max_length=15)
    locality = forms.CharField(
        max_length=120,
        required=False
    )
    class Meta:
        model = User

        fields = [
            'username',
            'email',
            'password'
        ]


class LoginForm(AuthenticationForm):
    pass


class IssueForm(forms.ModelForm):

    class Meta:
        model = Issue

        fields = [
            'title',
            'description',
            'image',
            'location'
        ]
class ProfileForm(forms.ModelForm):

    class Meta:
        model = UserProfile

        fields = [
            "profile_picture",
            "phone",
            "locality",
            "bio",
        ]

        widgets = {
            "bio": forms.Textarea(attrs={"rows": 4}),
        }
class CommentForm(forms.ModelForm):

    class Meta:
        model = Comment

        fields = [
            "comment"
        ]

        widgets = {
            "comment": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Write your comment..."
                }
            )
        }