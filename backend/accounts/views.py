"""Authentication, profile, and password recovery views."""

from django.conf import settings
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.middleware.csrf import get_token
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import UserProfile
from .serializers import (
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    UserSerializer,
)

User = get_user_model()


@api_view(["GET"])
@permission_classes([AllowAny])
def csrf_cookie_view(request):
    """Issue a CSRF token cookie for SPA session requests."""
    token = get_token(request)
    return Response({"csrfToken": token})


@api_view(["POST"])
@permission_classes([AllowAny])
def register_view(request):
    """Register a new user and start an authenticated session."""
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    login(request, user)
    return Response(
        {"user": UserSerializer(user).data, "csrfToken": get_token(request)},
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def login_view(request):
    """Authenticate user with email/password and establish session."""
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.validated_data["user"]
    UserProfile.objects.get_or_create(user=user)
    login(request, user)
    return Response({"user": UserSerializer(user).data, "csrfToken": get_token(request)})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """Log out the current user."""
    logout(request)
    return Response({"detail": "Logged out successfully.", "csrfToken": get_token(request)})


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me_view(request):
    """Retrieve or update the authenticated user's profile."""
    UserProfile.objects.get_or_create(user=request.user)
    if request.method == "GET":
        return Response({"user": UserSerializer(request.user).data, "csrfToken": get_token(request)})

    serializer = UserSerializer(request.user, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"user": serializer.data})


@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_request_view(request):
    """
    Generate a password reset link.
    Honesty requirement: when SMTP is not configured (console email backend),
    explicitly inform the client that an email was NOT actually sent.
    """
    serializer = PasswordResetRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    email = serializer.validated_data["email"].strip().lower()

    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user:
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        reset_url = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"
        send_mail(
            subject="Spotter AI — Password Reset Request",
            message=(
                f"Hello,\n\nUse the link below to reset your Spotter AI password:\n"
                f"{reset_url}\n\nIf you did not request this, please ignore this message."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )

    if settings.IS_CONSOLE_EMAIL:
        return Response(
            {
                "email_sent": False,
                "delivery_mode": "console",
                "detail": (
                    "SMTP email is not configured on this server. No real email was sent; "
                    "the reset link was written to the backend server console log for development."
                ),
            }
        )

    return Response(
        {
            "email_sent": True,
            "delivery_mode": "smtp",
            "detail": "If an account exists for that email, a password reset link has been sent.",
        }
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def password_reset_confirm_view(request):
    """Validate reset token and update password."""
    serializer = PasswordResetConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    uid = serializer.validated_data["uid"]
    token = serializer.validated_data["token"]
    new_password = serializer.validated_data["new_password"]

    try:
        user_id = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=user_id, is_active=True)
    except (ValueError, TypeError, OverflowError, User.DoesNotExist):
        return Response({"detail": "Invalid password reset link."}, status=status.HTTP_400_BAD_REQUEST)

    if not default_token_generator.check_token(user, token):
        return Response(
            {"detail": "Password reset token is invalid or has expired."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user.set_password(new_password)
    user.save(update_fields=["password"])
    return Response({"detail": "Password has been reset successfully. You may now log in."})
