from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TontineViewSet
from .views_membres import list_tontine_members, tontine_members_stats

router = DefaultRouter()
router.register(r'tontines', TontineViewSet, basename='tontine')

urlpatterns = [
    path('', include(router.urls)),

    path('tontines/<int:tontine_id>/membres/', list_tontine_members, name='tontine-membres'),

    path('tontines/<int:tontine_id>/membres/stats/', tontine_members_stats, name='tontine-membres-stats'),
]