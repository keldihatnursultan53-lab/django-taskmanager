from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from accounts.views import UserListView  # 12-АПТА

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/users/', UserListView.as_view(), name='user_list'),  # 12-АПТА
    path('api/auth/', include('accounts.urls')),
    path('api/', include('delivery.urls')),
    path('', include('web.urls')),
    path('', include('tasks.urls')),
    path('', include('tasks.urls')),
]