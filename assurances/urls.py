from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AssuranceViewSet

router = DefaultRouter()
router.register(r'assurances', AssuranceViewSet, basename='assurance')

urlpatterns = [
    path('', include(router.urls)),
]