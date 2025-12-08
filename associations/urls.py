from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AssociationViewSet
from .views_membres import list_association_members, association_members_stats

router = DefaultRouter()
router.register(r'associations', AssociationViewSet, basename='association')

urlpatterns = [
    path('', include(router.urls)),

    path('associations/<int:association_id>/membres/', list_association_members, name='association-membres'),

    path('associations/<int:association_id>/membres/stats/', association_members_stats, name='association-membres-stats'),
]