from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import BeneficiaireViewSet

router = DefaultRouter()
router.register(r'beneficiaires', BeneficiaireViewSet, basename='beneficiaire')

urlpatterns = [
    path('', include(router.urls)),
]