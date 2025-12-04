from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend

from .models import Association
from .serializers import (
    AssociationListSerializer,
    AssociationDetailSerializer,
    AssociationCreateSerializer,
    AssociationUpdateSerializer,
    AssociationStatusSerializer,
)
from .permissions import (
    IsAdminUser,
    IsCreatorOrReadOnly,
    IsSuperAdminOrCreator,
)


class AssociationViewSet(viewsets.ModelViewSet):

    queryset = Association.objects.all()
    permission_classes = [IsAuthenticated, IsCreatorOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['statut', 'created_by']
    search_fields = ['denomination', 'compte_om', 'compte_momo', 'compte_bancaire']
    ordering_fields = ['denomination', 'date_creation', 'created_at', 'frais_inscription']
    ordering = ['-created_at']

    def get_permissions(self):

        if self.action in ['list', 'retrieve']:
            return [IsCreatorOrReadOnly()]

        return [IsAuthenticated(), IsCreatorOrReadOnly()]

    def get_serializer_class(self):

        if self.action == 'list':
            return AssociationListSerializer
        elif self.action == 'create':
            return AssociationCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return AssociationUpdateSerializer
        return AssociationDetailSerializer

    def get_queryset(self):

        queryset = Association.objects.all()
        user = self.request.user

        if not user.is_authenticated:
            queryset = queryset.filter(statut='ACTIVE')
            return queryset

        my_associations = self.request.query_params.get('my_associations', None)
        if my_associations == 'true' and user.is_admin:
            queryset = queryset.filter(created_by=user)

        return queryset

    def get_serializer_context(self):

        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def perform_create(self, serializer):

        serializer.save(created_by=self.request.user)

    def destroy(self, request, *args, **kwargs):

        instance = self.get_object()

        if not instance.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez supprimer que les associations que vous avez créées."},
                status=status.HTTP_403_FORBIDDEN
            )

        self.perform_destroy(instance)
        return Response(
            {"detail": "Association supprimée avec succès."},
            status=status.HTTP_204_NO_CONTENT
        )

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsSuperAdminOrCreator])
    def change_status(self, request, pk=None):

        association = self.get_object()
        serializer = AssociationStatusSerializer(
            data=request.data,
            context={'request': request, 'instance': association}
        )

        if serializer.is_valid():
            association.statut = serializer.validated_data['statut']
            association.save()

            return Response(
                {
                    "detail": f"Statut changé en {association.get_statut_display()}",
                    "association": AssociationDetailSerializer(association, context={'request': request}).data
                },
                status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsSuperAdminOrCreator])
    def activate(self, request, pk=None):

        association = self.get_object()

        if not association.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez activer que les associations que vous avez créées."},
                status=status.HTTP_403_FORBIDDEN
            )

        association.activate()

        return Response(
            {
                "detail": "Association activée avec succès",
                "association": AssociationDetailSerializer(association, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsSuperAdminOrCreator])
    def deactivate(self, request, pk=None):

        association = self.get_object()

        if not association.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez désactiver que les associations que vous avez créées."},
                status=status.HTTP_403_FORBIDDEN
            )

        association.deactivate()

        return Response(
            {
                "detail": "Association désactivée avec succès",
                "association": AssociationDetailSerializer(association, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsSuperAdminOrCreator])
    def suspend(self, request, pk=None):

        association = self.get_object()

        if not association.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez suspendre que les associations que vous avez créées."},
                status=status.HTTP_403_FORBIDDEN
            )

        association.suspend()

        return Response(
            {
                "detail": "Association suspendue avec succès",
                "association": AssociationDetailSerializer(association, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def my_associations(self, request):

        if not request.user.is_admin:
            return Response(
                {"detail": "Seuls les administrateurs peuvent avoir des associations."},
                status=status.HTTP_403_FORBIDDEN
            )

        queryset = self.filter_queryset(
            Association.objects.filter(created_by=request.user)
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = AssociationListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = AssociationListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[])
    def stats(self, request):

        user = request.user

        if not user.is_authenticated:
            total = Association.objects.filter(statut='ACTIVE').count()
            stats = {
                'total_associations': total,
                'active': total,
                'inactive': 0,
                'suspended': 0,
            }
            return Response(stats)

        total = Association.objects.count()
        active = Association.objects.filter(statut='ACTIVE').count()
        inactive = Association.objects.filter(statut='INACTIVE').count()
        suspended = Association.objects.filter(statut='SUSPENDED').count()

        stats = {
            'total_associations': total,
            'active': active,
            'inactive': inactive,
            'suspended': suspended,
        }

        if user.is_admin:
            my_total = Association.objects.filter(created_by=user).count()
            my_active = Association.objects.filter(created_by=user, statut='ACTIVE').count()

            stats['my_associations'] = {
                'total': my_total,
                'active': my_active,
            }

        return Response(stats)
