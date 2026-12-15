import os

import jwt
from jwt import PyJWKClient
from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed


class KeycloakAuthentication(BaseAuthentication):
    def authenticate(self, request):
        parts = get_authorization_header(request).split()

        if not parts or parts[0].lower() != b"bearer":
            return None

        if len(parts) != 2:
            raise AuthenticationFailed("Nieprawidłowy nagłówek Bearer.")

        token = parts[1].decode("utf-8")
        issuer = os.environ.get("KEYCLOAK_ISSUER")
        jwks_url = os.environ.get("KEYCLOAK_JWKS_URL")

        if not issuer or not jwks_url:
            raise AuthenticationFailed("Brak konfiguracji Keycloak.")

        try:
            signing_key = PyJWKClient(jwks_url).get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=issuer,
                options={"verify_aud": False},
            )
        except Exception as error:
            raise AuthenticationFailed("Token Keycloak jest nieprawidłowy lub wygasł.") from error

        if claims.get("azp") != "auction-frontend":
            raise AuthenticationFailed("Token nie pochodzi od klienta auction-frontend.")

        subject = claims.get("sub")
        if not subject:
            raise AuthenticationFailed("Token nie zawiera identyfikatora użytkownika.")

        User = get_user_model()
        user, created = User.objects.get_or_create(
            username=f"kc_{subject}",
            defaults={
                "email": claims.get("email") or "",
                "first_name": claims.get("given_name") or "",
                "last_name": claims.get("family_name") or "",
            },
        )

        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])

        return user, claims

    def authenticate_header(self, request):
        return "Bearer"