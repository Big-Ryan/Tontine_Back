from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CotisationViewSet, CotisationManquanteViewSet

router = DefaultRouter()
router.register(r'cotisations', CotisationViewSet, basename='cotisation')
router.register(r'cotisations-manquantes', CotisationManquanteViewSet, basename='cotisation-manquante')

urlpatterns = [
    path('', include(router.urls)),
]