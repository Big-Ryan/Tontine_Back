from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import SouscriptionViewSet

router = DefaultRouter()
router.register(r'souscriptions', SouscriptionViewSet, basename='souscription')

urlpatterns = [
    path('', include(router.urls)),
]