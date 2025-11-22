from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views
from .views import (
    RegisterView,
    CustomTokenObtainPairView,
    LogoutView,
    UserProfileView,
    ChangePasswordView,
    AdminUserListView,
    AdminUserCreateView,
    AdminUserDetailView,
    SuperAdminUserListView,
    SuperAdminStatsView,
    current_user,
    check_role,
    check_permissions,
)

urlpatterns = [

    path('register/', RegisterView.as_view(), name='register'),

    path('login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),

    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    path('logout/', LogoutView.as_view(), name='logout'),

    path('me/', current_user, name='current_user'),

    path('profile/', UserProfileView.as_view(), name='user_profile'),

    path('change-password/', ChangePasswordView.as_view(), name='change_password'),

    path('check-role/', check_role, name='check_role'),

    path('check-permissions/', check_permissions, name='check_permissions'),

    path('admin/users/', AdminUserListView.as_view(), name='admin_user_list'),

    path('admin/users/create/', AdminUserCreateView.as_view(), name='admin_user_create'),

    path('admin/users/<int:pk>/', AdminUserDetailView.as_view(), name='admin_user_detail'),

    path('superadmin/users/', SuperAdminUserListView.as_view(), name='superadmin_user_list'),

    path('superadmin/stats/', SuperAdminStatsView.as_view(), name='superadmin_stats'),

    path('change-email/', views.change_email, name='change-email'),
]