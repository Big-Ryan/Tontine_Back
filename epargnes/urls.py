from django.urls import path, include
from rest_framework.routers import DefaultRouter

from epargnes.views import CaisseEpargneViewSet, EpargneViewSet

router = DefaultRouter()
router.register(r'caisses', CaisseEpargneViewSet, basename='caisse')
router.register(r'epargnes', EpargneViewSet, basename='epargne')

urlpatterns = [
    path('', include(router.urls)),
]