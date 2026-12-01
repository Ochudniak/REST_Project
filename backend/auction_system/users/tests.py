from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

User = get_user_model()
PASSWORD = "MocneHaslo123!"


class RegistrationTests(APITestCase):
    def setUp(self):
        self.data = {
            "username": "testuser",
            "email": "test@example.com",
            "password": PASSWORD,
        }

    def test_register_user(self):
        response = self.client.post(reverse("register"), self.data, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(pk=response.data["id"])
        self.assertEqual(user.username, self.data["username"])
        self.assertEqual(user.email, self.data["email"])
        self.assertTrue(user.check_password(PASSWORD))
        self.assertNotIn("password", response.data)

    def test_invalid_registration(self):
        User.objects.create_user(username="taken")

        for field, value in [
            ("username", "taken"),
            ("email", "invalid-email"),
            ("password", "short"),
        ]:
            with self.subTest(field=field):
                response = self.client.post(
                    reverse("register"), self.data | {field: value}, format="json"
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(field, response.data)
                self.assertEqual(User.objects.count(), 1)


class LoginTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="testlogin", password=PASSWORD)

    def test_login_returns_users_token(self):
        response = self.client.post(
            reverse("secure-login"),
            {"username": self.user.username, "password": PASSWORD},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["token"], Token.objects.get(user=self.user).key)

    def test_login_wrong_password(self):
        response = self.client.post(
            reverse("secure-login"),
            {"username": self.user.username, "password": "wrong"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(Token.objects.filter(user=self.user).exists())

    def test_login_missing_password(self):
        response = self.client.post(
            reverse("secure-login"), {"username": self.user.username}, format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)
        self.assertFalse(Token.objects.filter(user=self.user).exists())


class LegacyEndpointsTests(APITestCase):
    def test_old_endpoints_disabled(self):
        for method, path in [
            ("post", "/api/users/"),
            ("post", "/api/users/login/"),
            ("get", "/api/users/1/"),
        ]:
            with self.subTest(method=method, path=path):
                response = getattr(self.client, method)(path)
                self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class AuthenticationTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="testauth", email="testauth@example.com"
        )
        cls.token = Token.objects.create(user=cls.user)

    def test_profile_without_token(self):
        response = self.client.get(reverse("current-user"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_with_valid_token(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        response = self.client.get(reverse("current-user"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {"id": self.user.pk, "username": self.user.username, "email": self.user.email},
        )

    def test_profile_with_invalid_token(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token invalid")
        response = self.client.get(reverse("current-user"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_revokes_token(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        response = self.client.post(reverse("logout"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Token.objects.filter(user=self.user).exists())
        response = self.client.get(reverse("current-user"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_without_token(self):
        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
