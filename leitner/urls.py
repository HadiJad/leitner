from django.contrib import admin
from django.urls import path, include
from cards.views import logout_view, LoginWithReminderView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('i18n/', include('django.conf.urls.i18n')),
    path('login/', LoginWithReminderView.as_view(), name='login'),
    path('logout/', logout_view, name='logout'),
    path('', include('cards.urls')),
]
