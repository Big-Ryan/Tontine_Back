from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Sum, Count, DecimalField

from .permissions import (
    IsCotisationOwnerOrManager,
    CanVerifierPaiements,
    IsMemberOrManager
)
from django.db.models.functions import Coalesce
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from decimal import Decimal

from .models import Cotisation, CotisationManquante
from .serializers import (
    CotisationListSerializer,
    CotisationDetailSerializer,
    CotisationCreateSerializer,
    CotisationUpdateSerializer,
    CotisationStatsSerializer,
    CotisationManquanteSerializer
)
from .filters import CotisationFilter, CotisationManquanteFilter


class CotisationViewSet(viewsets.ModelViewSet):

    permission_classes = [IsCotisationOwnerOrManager]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = CotisationFilter
    search_fields = ['membre__first_name', 'membre__last_name', 'membre__email', 'tontine__denomination']
    ordering_fields = ['date_cotisation', 'montant', 'mois', 'annee', 'created_at']
    ordering = ['-annee', '-mois']

    def get_queryset(self):
        user = self.request.user

        if user.is_super_admin:
            return Cotisation.objects.all().select_related(
                'tontine', 'tontine__association', 'membre', 'souscription', 'enregistree_par'
            )

        tontines_gerees = Q(
            tontine__association__created_by=user
        ) | Q(
            tontine__created_by=user
        )

        mes_cotisations = Q(membre=user)

        return Cotisation.objects.filter(
            tontines_gerees | mes_cotisations
        ).select_related(
            'tontine', 'tontine__association', 'membre', 'souscription', 'enregistree_par'
        ).distinct()

    def get_serializer_class(self):
        if self.action == 'list':
            return CotisationListSerializer
        elif self.action == 'retrieve':
            return CotisationDetailSerializer
        elif self.action == 'create':
            return CotisationCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return CotisationUpdateSerializer
        return CotisationDetailSerializer

    def perform_destroy(self, instance):

        if not self.request.user.is_super_admin:
            raise PermissionError("Seuls les super administrateurs peuvent supprimer des cotisations.")
        instance.delete()

    @action(detail=False, methods=['get'], url_path='mes-cotisations')
    def mes_cotisations(self, request):

        cotisations = self.get_queryset().filter(membre=request.user)

        cotisations = self.filter_queryset(cotisations)

        page = self.paginate_queryset(cotisations)
        if page is not None:
            serializer = CotisationListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = CotisationListSerializer(cotisations, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='par-tontine/(?P<tontine_id>[^/.]+)')
    def par_tontine(self, request, tontine_id=None):

        cotisations = self.get_queryset().filter(tontine_id=tontine_id)

        cotisations = self.filter_queryset(cotisations)

        page = self.paginate_queryset(cotisations)
        if page is not None:
            serializer = CotisationListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = CotisationListSerializer(cotisations, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='par-membre/(?P<membre_id>[^/.]+)')
    def par_membre(self, request, membre_id=None):

        user = request.user

        if str(user.id) != membre_id and not user.is_super_admin:

            cotisations = self.get_queryset().filter(membre_id=membre_id)
            if not cotisations.exists():
                return Response(
                    {'detail': 'Vous n\'êtes pas autorisé à consulter ces cotisations.'},
                    status=status.HTTP_403_FORBIDDEN
                )

        cotisations = self.get_queryset().filter(membre_id=membre_id)

        cotisations = self.filter_queryset(cotisations)

        page = self.paginate_queryset(cotisations)
        if page is not None:
            serializer = CotisationListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = CotisationListSerializer(cotisations, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):

        tontine_id = request.query_params.get('tontine_id')
        membre_id = request.query_params.get('membre_id')

        queryset = self.get_queryset()

        if tontine_id:
            queryset = queryset.filter(tontine_id=tontine_id)

        if membre_id:
            queryset = queryset.filter(membre_id=membre_id)

        stats = queryset.aggregate(
            total_cotisations=Count('id'),
            cotisations_en_regle=Count('id', filter=Q(est_en_retard=False, est_payee=True)),
            cotisations_en_retard=Count('id', filter=Q(est_en_retard=True)),
            cotisations_non_payees=Count('id', filter=Q(est_payee=False)),
            montant_total_cotise=Coalesce(
                Sum('montant', filter=Q(est_payee=True)),
                Decimal('0.00'),
                output_field=DecimalField()
            ),
            montant_en_retard=Coalesce(
                Sum('montant', filter=Q(est_en_retard=True)),
                Decimal('0.00'),
                output_field=DecimalField()
            ),
        )

        if stats['total_cotisations'] > 0:
            stats['taux_paiement'] = round(
                (stats['cotisations_en_regle'] / stats['total_cotisations']) * 100,
                2
            )
        else:
            stats['taux_paiement'] = Decimal('0.00')

        serializer = CotisationStatsSerializer(stats)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='en-retard')
    def en_retard(self, request):

        cotisations = self.get_queryset().filter(est_en_retard=True)

        cotisations = self.filter_queryset(cotisations)

        page = self.paginate_queryset(cotisations)
        if page is not None:
            serializer = CotisationListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = CotisationListSerializer(cotisations, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='verifier-paiements', permission_classes=[CanVerifierPaiements])
    def verifier_paiements(self, request):

        tontine_id = request.data.get('tontine_id')

        if not tontine_id:
            return Response(
                {'detail': 'L\'ID de la tontine est requis.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = request.user

        from tontines.models import Tontine
        try:
            tontine = Tontine.objects.get(id=tontine_id)
        except Tontine.DoesNotExist:
            return Response(
                {'detail': 'Tontine non trouvée.'},
                status=status.HTTP_404_NOT_FOUND
            )

        if not tontine.can_be_modified_by(user):
            return Response(
                {'detail': 'Vous n\'êtes pas autorisé à vérifier les paiements de cette tontine.'},
                status=status.HTTP_403_FORBIDDEN
            )

        from .utils import verifier_cotisations_manquantes

        cotisations_manquantes = verifier_cotisations_manquantes(tontine)

        return Response({
            'detail': f'{len(cotisations_manquantes)} cotisations manquantes détectées.',
            'cotisations_manquantes': CotisationManquanteSerializer(cotisations_manquantes, many=True).data
        })


class CotisationManquanteViewSet(viewsets.ReadOnlyModelViewSet):

    permission_classes = [IsMemberOrManager]
    serializer_class = CotisationManquanteSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = CotisationManquanteFilter
    search_fields = ['membre__first_name', 'membre__last_name', 'tontine__denomination']
    ordering_fields = ['date_limite_depassee', 'montant_du', 'created_at']
    ordering = ['-annee', '-mois']

    def get_queryset(self):
        user = self.request.user

        if user.is_super_admin:
            return CotisationManquante.objects.all().select_related(
                'tontine', 'tontine__association', 'membre', 'souscription'
            )

        tontines_gerees = Q(
            tontine__association__created_by=user
        ) | Q(
            tontine__created_by=user
        )

        mes_manquements = Q(membre=user)

        return CotisationManquante.objects.filter(
            tontines_gerees | mes_manquements
        ).select_related(
            'tontine', 'tontine__association', 'membre', 'souscription'
        ).distinct()

    @action(detail=False, methods=['get'], url_path='par-tontine/(?P<tontine_id>[^/.]+)')
    def par_tontine(self, request, tontine_id=None):

        cotisations = self.get_queryset().filter(tontine_id=tontine_id)

        cotisations = self.filter_queryset(cotisations)

        page = self.paginate_queryset(cotisations)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(cotisations, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='par-membre/(?P<membre_id>[^/.]+)')
    def par_membre(self, request, membre_id=None):

        cotisations = self.get_queryset().filter(membre_id=membre_id)

        cotisations = self.filter_queryset(cotisations)

        page = self.paginate_queryset(cotisations)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(cotisations, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='non-reglees')
    def non_reglees(self, request):

        cotisations = self.get_queryset().filter(est_reglee=False)

        cotisations = self.filter_queryset(cotisations)

        page = self.paginate_queryset(cotisations)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(cotisations, many=True)
        return Response(serializer.data)