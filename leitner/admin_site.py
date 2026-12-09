from django.contrib.admin import AdminSite


class SuperuserAdminSite(AdminSite):
    """Restrict the Django admin to superusers only."""

    def has_permission(self, request):
        return request.user.is_active and request.user.is_superuser
