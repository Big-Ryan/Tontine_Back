from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum, Q, Avg

from .models import Assurance
from .serializers import (
    AssuranceListSerializer,
    AssuranceDetailSerializer,
    AssuranceCreateSerializer,
    AssuranceUpdateSerializer
)
from .permissions import AssurancePermission, IsAssociationManager


class AssuranceViewSet(viewsets.ModelViewSet):

    permission_classes = [AssurancePermission]

    def get_queryset(self):

        user = self.request.user

        if user.is_super_admin:
            queryset = Assurance.objects.all()
        elif user.is_admin:
            queryset = Assurance.objects.filter(
                Q(association__created_by=user) |
                Q(association__gestionnaire=user)
            )
        else:
            queryset = Assurance.objects.filter(membre=user)

        queryset = queryset.select_related(
            'membre',
            'association',
            'valide_par',
            'enregistre_par'
        )

        return queryset

    def get_serializer_class(self):

        if self.action == 'list':
            return AssuranceListSerializer
        elif self.action == 'create':
            return AssuranceCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return AssuranceUpdateSerializer
        return AssuranceDetailSerializer

    def get_permissions(self):

        if self.action in ['suspendre', 'reactiver', 'annuler']:
            return [IsAssociationManager()]
        return super().get_permissions()

    @action(detail=True, methods=['post'])
    def suspendre(self, request, pk=None):

        assurance = self.get_object()
        assurance.suspendre()

        return Response({
            'message': 'Assurance suspendue avec succès',
            'assurance': self.get_serializer(assurance).data
        })

    @action(detail=True, methods=['post'])
    def reactiver(self, request, pk=None):

        assurance = self.get_object()
        assurance.reactiver()

        return Response({
            'message': 'Assurance réactivée avec succès',
            'assurance': self.get_serializer(assurance).data
        })

    @action(detail=True, methods=['post'])
    def annuler(self, request, pk=None):

        assurance = self.get_object()
        assurance.annuler()

        return Response({
            'message': 'Assurance annulée',
            'assurance': self.get_serializer(assurance).data
        })

    @action(detail=False, methods=['get'])
    def statistiques(self, request):

        queryset = self.get_queryset()

        association_id = request.query_params.get('association')
        if association_id:
            queryset = queryset.filter(association_id=association_id)

        stats = {
            'total_assurances': queryset.count(),
            'assurances_completes': queryset.filter(est_complet=True).count(),
            'assurances_en_cours': queryset.filter(statut='EN_COURS').count(),
            'assurances_suspendues': queryset.filter(statut='SUSPENDU').count(),
            'montant_total_assure': queryset.aggregate(total=Sum('montant_total'))['total'] or 0,
            'montant_total_paye': queryset.aggregate(total=Sum('montant_paye'))['total'] or 0,
            'taux_completion_moyen': queryset.aggregate(avg=Avg('montant_paye'))['avg'] or 0,
        }

        return Response(stats)
