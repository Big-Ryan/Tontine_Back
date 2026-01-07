from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum, Q
from decimal import Decimal

from .models import Paiement
from .serializers import (
    PaiementListSerializer,
    PaiementDetailSerializer,
    PaiementCreateSerializer,
    PaiementValidationSerializer,
    PaiementStatsSerializer
)
from .permissions import PaiementPermission, CanValidatePaiement


class PaiementViewSet(viewsets.ModelViewSet):

    permission_classes = [PaiementPermission]

    def get_queryset(self):

        user = self.request.user

        if user.is_super_admin:

            queryset = Paiement.objects.all()
        elif user.is_admin:

            queryset = Paiement.objects.filter(
                Q(association__created_by=user) |
                Q(association__gestionnaire=user)
            )
        else:

            queryset = Paiement.objects.filter(membre=user)

        queryset = queryset.select_related(
            'membre',
            'association',
            'valide_par',
            'enregistre_par'
        ).prefetch_related(
            'cotisations',
            'sanctions',
            'epargnes',
            'assurances'
        )

        return queryset

    def get_serializer_class(self):

        if self.action == 'list':
            return PaiementListSerializer
        elif self.action == 'create':
            return PaiementCreateSerializer
        elif self.action == 'valider':
            return PaiementValidationSerializer
        return PaiementDetailSerializer

    def get_permissions(self):

        if self.action == 'valider':
            return [CanValidatePaiement()]
        return super().get_permissions()

    @action(detail=True, methods=['post'], permission_classes=[CanValidatePaiement])
    def valider(self, request, pk=None):

        paiement = self.get_object()
        serializer = self.get_serializer(
            data=request.data,
            context={'request': request, 'paiement': paiement}
        )
        serializer.is_valid(raise_exception=True)

        if serializer.validated_data['valider']:
            paiement.valider(request.user)
            message = "Paiement validé avec succès"
        else:
            paiement.annuler_validation()
            message = "Validation annulée avec succès"

        commentaire = serializer.validated_data.get('commentaire')
        if commentaire:
            paiement.commentaire = (paiement.commentaire or '') + f"\n[{request.user.get_full_name()}]: {commentaire}"
            paiement.save()

        return Response({
            'message': message,
            'paiement': PaiementDetailSerializer(paiement, context={'request': request}).data
        })

    @action(detail=False, methods=['get'])
    def statistiques(self, request):

        queryset = self.get_queryset()

        association_id = request.query_params.get('association')
        if association_id:
            queryset = queryset.filter(association_id=association_id)

        stats = {
            'total_paiements': queryset.count(),
            'paiements_valides': queryset.filter(est_valide=True).count(),
            'paiements_en_attente': queryset.filter(est_valide=False).count(),
            'montant_total': queryset.aggregate(total=Sum('montant'))['total'] or Decimal('0.00'),
            'montant_valide': queryset.filter(est_valide=True).aggregate(total=Sum('montant'))['total'] or Decimal(
                '0.00'),
            'montant_en_attente': queryset.filter(est_valide=False).aggregate(total=Sum('montant'))['total'] or Decimal(
                '0.00'),
        }

        montant_cotisations = Decimal('0.00')
        montant_sanctions = Decimal('0.00')
        montant_epargnes = Decimal('0.00')
        montant_assurances = Decimal('0.00')

        for paiement in queryset:
            montant_cotisations += paiement.get_montant_cotisations()
            montant_sanctions += paiement.get_montant_sanctions()
            montant_epargnes += paiement.get_montant_epargnes()
            montant_assurances += paiement.get_montant_assurances()

        stats.update({
            'montant_cotisations': montant_cotisations,
            'montant_sanctions': montant_sanctions,
            'montant_epargnes': montant_epargnes,
            'montant_assurances': montant_assurances,
        })

        serializer = PaiementStatsSerializer(stats)
        return Response(serializer.data)
