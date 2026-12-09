from django.contrib.admin.apps import AdminConfig


class SuperuserAdminConfig(AdminConfig):
    default_site = 'leitner.admin_site.SuperuserAdminSite'
