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
            },
            'superadmin_endpoints': {
                'all_users': '/api/auth/superadmin/users/',
                'stats': '/api/auth/superadmin/stats/',
            },
            'associations': {
                'list': '/api/associations/',
                'create': '/api/associations/',
                'detail': '/api/associations/<id>/',
                'update': '/api/associations/<id>/',
                'delete': '/api/associations/<id>/',
                'my_associations': '/api/associations/my_associations/',
                'stats': '/api/associations/stats/',
                'activate': '/api/associations/<id>/activate/',
                'deactivate': '/api/associations/<id>/deactivate/',
                'suspend': '/api/associations/<id>/suspend/',
                'change_status': '/api/associations/<id>/change_status/',
                'assign_gestionaire': '/api/associations/<id>/assign_gestionnaire/',
                'remove_gestionaire': '/api/associations/<id>/remove_gestionnaire/',
                'list_members': '/api/associations/<id>/members/',
                'members_stats': '/api/associations/<id>/members/stats/',
                'add_member': '/api/associations/<id>/add_member/',
                'remove_member': '/api/associations/<id>/remove_member/',
            },
            'tontines': {
                'list': '/api/tontines/',
                'create': '/api/tontines/',
                'detail': '/api/tontines/<id>/',
                'update': '/api/tontines/<id>/',
                'delete': '/api/tontines/<id>/',
                'my_tontines': '/api/tontines/my_tontines/',
                'by_association': '/api/tontines/by_association/?association_id=<id>',
                'stats': '/api/tontines/stats/',
                'activate': '/api/tontines/<id>/activate/',
                'deactivate': '/api/tontines/<id>/deactivate/',
                'block': '/api/tontines/<id>/block/',
                'unblock': '/api/tontines/<id>/unblock/',
                'change_status': '/api/tontines/<id>/change_status/',
                'list_of_members': '/api/tontines/<id>/members/',
                'add_member': '/api/tontines/<id>/add_member/',
                'remove_member': '/api/tontines/<id>/remove_member/',
            },
            'candidatures': {
                'list': '/api/candidatures/',
                'create': '/api/candidatures/',
                'detail': '/api/candidatures/<id>/',
                'mes_candidatures': '/api/candidatures/mes_candidatures/',
                'by_association': '/api/candidatures/by_association/?association_id=<id>',
                'stats': '/api/candidatures/stats/',
                'process': '/api/candidatures/<id>/process/',
                'accepter': '/api/candidatures/<id>/accepter/',
                'refuser': '/api/candidatures/<id>/refuser/',
                'annuler': '/api/candidatures/<id>/annuler/',
            },
            'souscriptions': {
                'list': '/api/souscriptions/',
                'create': '/api/souscriptions/',
                'detail': '/api/souscriptions/<id>/',
                'mes_souscriptions': '/api/souscriptions/mes_souscriptions/',
                'by_tontine': '/api/souscriptions/by_tontine/?tontine_id=<id>',
                'activer': '/api/souscriptions/<id>/activer/',
                'desactiver': '/api/souscriptions/<id>/desactiver/',
                'stats': '/api/souscriptions/stats/',
            }
        }
    })

urlpatterns = [

    path('admin/', admin.site.urls),

    path('api/', api_root, name='api_root'),

    path('api/auth/', include('accounts.urls')),

    path('api/', include('associations.urls')),

    path('api/', include('tontines.urls')),

    path('api/', include('candidatures.urls')),

    path('api/', include('souscriptions.urls')),

    path('api/', include('sanctions.urls')),

    path('api/', include('beneficiaires.urls')),

    path('api/', include('cotisations.urls')),

    path('api/', include('paiements.urls')),

    path('api/', include('assurances.urls')),

    path('api/', include('epargnes.urls')),

    path('api/', include('requetes.urls')),

]
