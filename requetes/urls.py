from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RequeteViewSet

router = DefaultRouter()
router.register(r'requetes', RequeteViewSet, basename='requete')

urlpatterns = [
    path('', include(router.urls)),
]