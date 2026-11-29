from django.urls import path

from .views import RegisterView, SecureLoginView, CurrentUserView, LogoutView

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("auth/login/", SecureLoginView.as_view(), name="secure-login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/me/", CurrentUserView.as_view(), name="current-user"),
]
