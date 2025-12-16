from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Count
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend

from .models import Tontine
from associations.models import Association
from .serializers import (
    TontineListSerializer,
    TontineDetailSerializer,
    TontineCreateSerializer,
    TontineUpdateSerializer,
    TontineStatusSerializer,
    TontineStatsSerializer,
)
from .permissions import (
    IsAssociationCreatorOrReadOnly,
    CanCreateTontineInAssociation,
    IsSuperAdminOrAssociationCreator,
)


class TontineViewSet(viewsets.ModelViewSet):

    queryset = Tontine.objects.select_related('association', 'created_by').all()
    permission_classes = [IsAuthenticated, IsAssociationCreatorOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['association', 'periodicite', 'est_active', 'est_bloquee', 'created_by']
    search_fields = ['denomination', 'association__denomination']
    ordering_fields = ['denomination', 'date_debut', 'date_fin', 'created_at']
    ordering = ['-created_at']

    def get_serializer_class(self):

        if self.action == 'list':
            return TontineListSerializer
        elif self.action == 'create':
            return TontineCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return TontineUpdateSerializer
        return TontineDetailSerializer

    def get_queryset(self):

        queryset = Tontine.objects.select_related('association', 'created_by').all()
        user = self.request.user

        if user.is_super_admin:
            association_id = self.request.query_params.get('association_id', None)
            if association_id:
                queryset = queryset.filter(association_id=association_id)

            my_tontines = self.request.query_params.get('my_tontines', None)
            if my_tontines == 'true':
                queryset = queryset.filter(association__created_by=user)

            return queryset

        if user.is_admin:
            from django.db.models import Q

            queryset = queryset.filter(
                Q(association__created_by=user) |
                Q(association__gestionnaire=user)
            )

            association_id = self.request.query_params.get('association_id', None)
            if association_id:
                queryset = queryset.filter(association_id=association_id)

            return queryset

        if user.is_member:
            queryset = queryset.filter(association__membres=user)

            association_id = self.request.query_params.get('association_id', None)
            if association_id:
                queryset = queryset.filter(association_id=association_id)

            return queryset

        association_id = self.request.query_params.get('association_id', None)
        if association_id:
            queryset = queryset.filter(association_id=association_id)

        ongoing = self.request.query_params.get('ongoing', None)
        if ongoing == 'true':
            today = timezone.now().date()
            queryset = queryset.filter(
                date_debut__lte=today,
                date_fin__gte=today,
                est_active=True,
                est_bloquee=False
            )

        finished = self.request.query_params.get('finished', None)
        if finished == 'true':
            today = timezone.now().date()
            queryset = queryset.filter(date_fin__lt=today)

        return queryset

    def get_serializer_context(self):

        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def get_permissions(self):

        if self.action == 'create':
            return [IsAuthenticated(), CanCreateTontineInAssociation()]
        elif self.action in ['update', 'partial_update', 'destroy', 'activate', 'deactivate', 'block', 'unblock',
                             'change_status']:
            return [IsAuthenticated(), IsSuperAdminOrAssociationCreator()]
        return super().get_permissions()

    def perform_create(self, serializer):

        serializer.save(created_by=self.request.user)

    def destroy(self, request, *args, **kwargs):

        instance = self.get_object()

        if not instance.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez supprimer que les tontines de vos propres associations."},
                status=status.HTTP_403_FORBIDDEN
            )

        self.perform_destroy(instance)
        return Response(
            {"detail": "Tontine supprimée avec succès."},
            status=status.HTTP_204_NO_CONTENT
        )

    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):

        tontine = self.get_object()

        if not tontine.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez activer que les tontines de vos propres associations."},
                status=status.HTTP_403_FORBIDDEN
            )

        tontine.activate()

        return Response(
            {
                "detail": "Tontine activée avec succès",
                "tontine": TontineDetailSerializer(tontine, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):

        tontine = self.get_object()

        if not tontine.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez désactiver que les tontines de vos propres associations."},
                status=status.HTTP_403_FORBIDDEN
            )

        tontine.deactivate()

        return Response(
            {
                "detail": "Tontine désactivée avec succès",
                "tontine": TontineDetailSerializer(tontine, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def block(self, request, pk=None):

        tontine = self.get_object()

        if not tontine.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez bloquer que les tontines de vos propres associations."},
                status=status.HTTP_403_FORBIDDEN
            )

        tontine.block()

        return Response(
            {
                "detail": "Tontine bloquée avec succès",
                "tontine": TontineDetailSerializer(tontine, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def unblock(self, request, pk=None):

        tontine = self.get_object()

        if not tontine.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez débloquer que les tontines de vos propres associations."},
                status=status.HTTP_403_FORBIDDEN
            )

        tontine.unblock()

        return Response(
            {
                "detail": "Tontine débloquée avec succès",
                "tontine": TontineDetailSerializer(tontine, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def change_status(self, request, pk=None):

        tontine = self.get_object()

        serializer = TontineStatusSerializer(
            data=request.data,
            context={'request': request, 'instance': tontine}
        )

        if serializer.is_valid():
            if 'est_active' in serializer.validated_data:
                tontine.est_active = serializer.validated_data['est_active']
            if 'est_bloquee' in serializer.validated_data:
                tontine.est_bloquee = serializer.validated_data['est_bloquee']

            tontine.save()

            return Response(
                {
                    "detail": "Statuts modifiés avec succès",
                    "tontine": TontineDetailSerializer(tontine, context={'request': request}).data
                },
                status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def my_tontines(self, request):

        if not request.user.is_admin:
            return Response(
                {"detail": "Seuls les administrateurs peuvent avoir des tontines."},
                status=status.HTTP_403_FORBIDDEN
            )

        from django.db.models import Q

        queryset = self.filter_queryset(
            Tontine.objects.filter(
                Q(association__created_by=request.user) |
                Q(association__gestionnaire=request.user)
            )
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = TontineListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = TontineListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_association(self, request):

        association_id = request.query_params.get('association_id')

        if not association_id:
            return Response(
                {"detail": "Le paramètre 'association_id' est requis."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            association = Association.objects.get(id=association_id)
        except Association.DoesNotExist:
            return Response(
                {"detail": "Association non trouvée."},
                status=status.HTTP_404_NOT_FOUND
            )

        queryset = self.filter_queryset(
            Tontine.objects.filter(association=association)
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = TontineListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = TontineListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):

        user = request.user
        association_id = request.query_params.get('association_id')

        if association_id:
            queryset = Tontine.objects.filter(association_id=association_id)
        elif user.is_admin and not user.is_super_admin:
            queryset = Tontine.objects.filter(association__created_by=user)
        else:
            queryset = Tontine.objects.all()

        today = timezone.now().date()

        stats = {
            'total_tontines': queryset.count(),
            'tontines_actives': queryset.filter(est_active=True, est_bloquee=False).count(),
            'tontines_bloquees': queryset.filter(est_bloquee=True).count(),
            'tontines_en_cours': queryset.filter(
                date_debut__lte=today,
                date_fin__gte=today,
                est_active=True,
                est_bloquee=False
            ).count(),
            'tontines_terminees': queryset.filter(date_fin__lt=today).count(),
        }

        serializer = TontineStatsSerializer(stats)
        return Response(serializer.data)
