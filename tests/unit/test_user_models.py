"""
T206 — User model tests: email-based auth, unique email, is_active/is_staff defaults.
"""

import pytest
from django.contrib.auth import authenticate
from django.db import IntegrityError

from apps.core.models import User
from tests.factories import UserFactory


@pytest.mark.django_db
class TestUserModel:
    def test_username_field_is_email(self):
        assert User.USERNAME_FIELD == "email"

    def test_required_fields(self):
        assert "username" in User.REQUIRED_FIELDS

    def test_is_active_default_true(self):
        user = UserFactory()
        assert user.is_active is True

    def test_is_staff_default_false(self):
        user = UserFactory()
        assert user.is_staff is False

    def test_unique_email_enforced(self):
        UserFactory(email="dup@example.com", username="user1")
        with pytest.raises(IntegrityError):
            User.objects.create_user(
                username="user2", email="dup@example.com", password="Pass123!"
            )

    def test_authenticate_by_email(self):
        user = UserFactory(email="login@example.com")
        user.set_password("SecureP@ss1")
        user.save()
        result = authenticate(username="login@example.com", password="SecureP@ss1")
        assert result == user

    def test_wrong_password_returns_none(self):
        user = UserFactory(email="wrong@example.com")
        user.set_password("RealPass123!")
        user.save()
        result = authenticate(username="wrong@example.com", password="WrongPass")
        assert result is None

    def test_inactive_user_cannot_authenticate(self):
        user = UserFactory(email="inactive@example.com", is_active=False)
        user.set_password("Pass123!")
        user.save()
        result = authenticate(username="inactive@example.com", password="Pass123!")
        assert result is None

    def test_arabic_username_supported(self):
        user = UserFactory(username="أحمد", email="ahmed@example.com")
        assert user.username == "أحمد"
