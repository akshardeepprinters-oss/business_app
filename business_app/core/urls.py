from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.conf.urls.i18n import i18n_patterns
from django.shortcuts import redirect
from django.views.i18n import set_language

urlpatterns = [
    # Django Admin
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    # System health (Redis + DB + Celery + cache via django-health-check)
    path("health/", include("health_check.urls")),
]

urlpatterns += i18n_patterns(
    # Accounts (login/logout, dashboards)
    path("accounts/", include(("accounts.urls", "accounts"), namespace="accounts")),

    # Jobs
    path("jobs/", include(("jobs.urls", "jobs"), namespace="jobs")),

    # Payments
    path("payments/", include(("payments.urls", "payments"), namespace="payments")),

    # Management (consolidated suppliers, reports, additions)
    path("management/", include(("management.urls", "management"), namespace="management")),

    # Core functionality (backup management)
    path("core/", include(("core.urls_core", "core"), namespace="core")),

    # Root URL → redirect to custom login
    path("", lambda request: redirect("accounts:login")),
)

# Serve media & static in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)