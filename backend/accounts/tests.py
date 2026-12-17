"""Integration tests for authentication, registration, profile, and password reset."""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_register_login_me_logout_flow():
    client = APIClient()
    reg_res = client.post(
        reverse("auth-register"),
        {
            "email": "driver@spotter.test",
            "password": "StrongPassword123!",
            "first_name": "Alex",
            "last_name": "Mercer",
            "company_name": "Spotter Fleet",
        },
        format="json",
    )
    assert reg_res.status_code == 201
    assert reg_res.data["user"]["email"] == "driver@spotter.test"

    me_res = client.get(reverse("auth-me"))
    assert me_res.status_code == 200
    assert me_res.data["user"]["company_name"] == "Spotter Fleet"

    logout_res = client.post(reverse("auth-logout"))
    assert logout_res.status_code == 200

    unauth_res = client.get(reverse("auth-me"))
    assert unauth_res.status_code == 403

    login_res = client.post(
        reverse("auth-login"),
        {"email": "driver@spotter.test", "password": "StrongPassword123!"},
        format="json",
    )
    assert login_res.status_code == 200


@pytest.mark.django_db
def test_password_reset_honest_console_mode():
    client = APIClient()
    res = client.post(
        reverse("auth-password-reset"),
        {"email": "nobody@spotter.test"},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["email_sent"] is False
    assert res.data["delivery_mode"] == "console"
