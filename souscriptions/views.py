from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Sum
from django_filters.rest_framework import DjangoFilterBackend

from .models import Souscription
from tontines.models import Tontine
from associations.models import Association
from candidatures.models import Candidature
from .serializers import (
    SouscriptionListSerializer,
    SouscriptionDetailSerializer,
    SouscriptionCreateSerializer,
    SouscriptionUpdateSerializer,
    SouscriptionStatsSerializer,
)
from .permissions import (
    IsMemberWithAcceptedCandidature,
    CanModifySouscription,
)


class SouscriptionViewSet(viewsets.ModelViewSet):

    queryset = Souscription.objects.select_related('membre', 'tontine', 'tontine__association').all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['tontine', 'est_actif', 'nombre_parts']
    search_fields = ['nom_souscription', 'membre__username', 'membre__email', 'tontine__denomination']
    ordering_fields = ['date_souscription', 'nombre_parts']
    ordering = ['-date_souscription']

    def get_serializer_class(self):

        if self.action == 'list':
            return SouscriptionListSerializer
        elif self.action == 'create':
            return SouscriptionCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return SouscriptionUpdateSerializer
        return SouscriptionDetailSerializer

    def get_queryset(self):
        user = self.request.user

        if user.is_super_admin:
            queryset = Souscription.objects.all()

        elif user.is_admin:
            queryset = Souscription.objects.filter(
                Q(tontine__association__created_by=user) |
                Q(tontine__association__gestionnaire=user)
            )

        elif user.is_member:
            queryset = Souscription.objects.filter(membre=user)

        else:
            queryset = Souscription.objects.none()

        tontine_id = self.request.query_params.get('tontine_id')
        if tontine_id:
            queryset = queryset.filter(tontine_id=tontine_id)

        association_id = self.request.query_params.get('association_id')
        if association_id:
            queryset = queryset.filter(tontine__association_id=association_id)

        return queryset.select_related('membre', 'tontine', 'tontine__association')

    def get_permissions(self):

        if self.action == 'create':
            return [IsAuthenticated(), IsMemberWithAcceptedCandidature()]
        elif self.action in ['retrieve', 'list']:
            return [IsAuthenticated()]
        elif self.action in ['update', 'partial_update', 'activer', 'desactiver']:
            return [IsAuthenticated(), CanModifySouscription()]
        elif self.action == 'destroy':
            return [IsAuthenticated(), CanModifySouscription()]
        return super().get_permissions()

    def get_serializer_context(self):

        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def retrieve(self, request, *args, **kwargs):

        instance = self.get_object()

        if not instance.can_be_viewed_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez voir que vos propres souscriptions ou celles de vos associations."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def perform_create(self, serializer):

        serializer.save(membre=self.request.user)

    def destroy(self, request, *args, **kwargs):

        instance = self.get_object()


        if not instance.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez supprimer que vos propres souscriptions."},
                status=status.HTTP_403_FORBIDDEN
            )

        self.perform_destroy(instance)
        return Response(
            {"detail": "Souscription supprimée avec succès."},
            status=status.HTTP_204_NO_CONTENT
        )

    @action(detail=True, methods=['post'])
    def activer(self, request, pk=None):

        souscription = self.get_object()

        if not souscription.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez activer que vos propres souscriptions."},
                status=status.HTTP_403_FORBIDDEN
            )

        souscription.activer()

        return Response(
            {
                "detail": "Souscription activée avec succès",
                "souscription": SouscriptionDetailSerializer(souscription, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def desactiver(self, request, pk=None):

        souscription = self.get_object()

        if not souscription.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez désactiver que vos propres souscriptions."},
                status=status.HTTP_403_FORBIDDEN
            )

        souscription.desactiver()

        return Response(
            {
                "detail": "Souscription désactivée avec succès",
                "souscription": SouscriptionDetailSerializer(souscription, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['get'])
    def mes_souscriptions(self, request):

        if not request.user.is_member:
            return Response(
                {"detail": "Cette action est réservée aux membres."},
                status=status.HTTP_403_FORBIDDEN
            )

        queryset = self.filter_queryset(
            Souscription.objects.filter(membre=request.user)
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = SouscriptionListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = SouscriptionListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_tontine(self, request):

        tontine_id = request.query_params.get('tontine_id')

        if not tontine_id:
            return Response(
                {"detail": "Le paramètre 'tontine_id' est requis."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            tontine = Tontine.objects.get(id=tontine_id)
        except Tontine.DoesNotExist:
            return Response(
                {"detail": "Tontine non trouvée."},
                status=status.HTTP_404_NOT_FOUND
            )

        if not (request.user.is_super_admin or tontine.association.created_by == request.user):

            if request.user.is_member:
                try:
                    Candidature.objects.get(
                        membre=request.user,
                        association=tontine.association,
                        statut='ACCEPTEE'
                    )
                except Candidature.DoesNotExist:
                    return Response(
                        {"detail": "Vous devez avoir une candidature acceptée pour voir ces souscriptions."},
                        status=status.HTTP_403_FORBIDDEN
                    )
            else:
                return Response(
                    {"detail": "Vous ne pouvez voir que les souscriptions de vos associations."},
                    status=status.HTTP_403_FORBIDDEN
                )

        queryset = self.filter_queryset(
            Souscription.objects.filter(tontine=tontine)
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = SouscriptionListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = SouscriptionListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):

        user = request.user
        tontine_id = request.query_params.get('tontine_id')
        association_id = request.query_params.get('association_id')

        if tontine_id:
            try:
                tontine = Tontine.objects.get(id=tontine_id)
                if not (user.is_super_admin or tontine.association.created_by == user):
                    return Response(
                        {"detail": "Vous ne pouvez voir que les stats de vos tontines."},
                        status=status.HTTP_403_FORBIDDEN
                    )
                queryset = Souscription.objects.filter(tontine=tontine)
            except Tontine.DoesNotExist:
                return Response(
                    {"detail": "Tontine non trouvée."},
                    status=status.HTTP_404_NOT_FOUND
                )
        elif association_id:
            try:
                association = Association.objects.get(id=association_id)
                if not (user.is_super_admin or association.created_by == user):
                    return Response(
                        {"detail": "Vous ne pouvez voir que les stats de vos associations."},
                        status=status.HTTP_403_FORBIDDEN
                    )
                queryset = Souscription.objects.filter(tontine__association=association)
            except Association.DoesNotExist:
                return Response(
                    {"detail": "Association non trouvée."},
                    status=status.HTTP_404_NOT_FOUND
                )
        elif user.is_super_admin:
            queryset = Souscription.objects.all()
        elif user.is_admin:
            queryset = Souscription.objects.filter(tontine__association__created_by=user)
        elif user.is_member:
            queryset = Souscription.objects.filter(membre=user)
        else:
            queryset = Souscription.objects.none()

        stats = {
            'total_souscriptions': queryset.count(),
            'souscriptions_actives': queryset.filter(est_actif=True).count(),
            'souscriptions_inactives': queryset.filter(est_actif=False).count(),
            'total_parts': queryset.aggregate(total=Sum('nombre_parts'))['total'] or 0,
        }

        serializer = SouscriptionStatsSerializer(stats)
        return Response(serializer.data)
