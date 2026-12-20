from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView
from rest_framework.routers import DefaultRouter

from accounts.views import LoginView, LogoutView, MeView, RefreshView
from billing.views import DocumentViewSet, IssuersView, IssuerView, SeriesView, TaxView
from platforms.views import MyPlatformsView

router = DefaultRouter()
router.register("billing/documents", DocumentViewSet, basename="documents")
urlpatterns = [
    path("api/v1/platforms/", MyPlatformsView.as_view(), name="my-platforms"),
    path("api/v1/auth/token/", LoginView.as_view(), name="token"),
    path("api/v1/auth/token/refresh/", RefreshView.as_view(), name="token-refresh"),
    path("api/v1/auth/logout/", LogoutView.as_view(), name="logout"),
    path("api/v1/me/", MeView.as_view(), name="me"),
    path("api/v1/billing/issuers/", IssuersView.as_view(), name="issuers"),
    path("api/v1/billing/issuer/", IssuerView.as_view(), name="issuer"),
    path("api/v1/billing/series/", SeriesView.as_view(), name="series"),
    path("api/v1/billing/tax-categories/", TaxView.as_view(), name="tax-categories"),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/", include(router.urls)),
]
