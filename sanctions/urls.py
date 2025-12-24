from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SanctionViewSet

router = DefaultRouter()
router.register(r'sanctions', SanctionViewSet, basename='sanction')

urlpatterns = [
    path('', include(router.urls)),
]