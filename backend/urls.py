from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

def api_root(request):

    return JsonResponse({
        'message': 'Bienvenue sur l\'API Dream Team',
        'endpoints': {
            'admin_panel': '/admin/',
            'auth': {
                'register': '/api/auth/register/',
                'login': '/api/auth/login/',
                'logout': '/api/auth/logout/',
                'token_refresh': '/api/auth/token/refresh/',
                'profile': '/api/auth/profile/',
                'me': '/api/auth/me/',
                'change_password': '/api/auth/change-password/',
                'check_role': '/api/auth/check-role/',
            },
            'admin_endpoints': {
                'users_list': '/api/auth/admin/users/',
                'create_user': '/api/auth/admin/users/create/',
                'user_detail': '/api/auth/admin/users/<id>/',
            }
        }
    })

urlpatterns = [

    path('admin/', admin.site.urls),

    path('api/', api_root, name='api_root'),

    path('api/auth/', include('accounts.urls')),
]
