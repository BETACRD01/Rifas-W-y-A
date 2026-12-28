from django.urls import path
from drf_spectacular.views import SpectacularAPIView

from accounts.views import LoginView, LogoutView, MeView, RefreshView
from common.health import health

urlpatterns = [
    path("health/", health, name="health"),
    path("api/v1/auth/token/", LoginView.as_view(), name="token"),
    path("api/v1/auth/token/refresh/", RefreshView.as_view(), name="token-refresh"),
    path("api/v1/auth/logout/", LogoutView.as_view(), name="logout"),
    path("api/v1/me/", MeView.as_view(), name="me"),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
]
