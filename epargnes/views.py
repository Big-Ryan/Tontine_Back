from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum, Q

from .models import CaisseEpargne, Epargne
from .serializers import (
    CaisseEpargneListSerializer,
    CaisseEpargneDetailSerializer,
    CaisseEpargneCreateSerializer,
    EpargneListSerializer,
    EpargneDetailSerializer,
    EpargneCreateSerializer,
    EpargneStatsSerializer
)
from .permissions import (
    CaisseEpargnePermission,
    EpargnePermission,
    CanValidateEpargne
)


class CaisseEpargneViewSet(viewsets.ModelViewSet):

    permission_classes = [CaisseEpargnePermission]

    def get_queryset(self):

        user = self.request.user

        if user.is_super_admin:
            queryset = CaisseEpargne.objects.all()
        elif user.is_admin:
            queryset = CaisseEpargne.objects.filter(
                Q(association__created_by=user) |
                Q(association__gestionnaire=user)
            )
        else:

            queryset = CaisseEpargne.objects.filter(
                Q(membre=user) |
                Q(type_epargne='COLLECTIVE', association__membres=user)
            ).distinct()

        queryset = queryset.select_related(
            'association',
            'membre',
            'creee_par'
        )

        return queryset

    def get_serializer_class(self):

        if self.action == 'list':
            return CaisseEpargneListSerializer
        elif self.action == 'create':
            return CaisseEpargneCreateSerializer
        return CaisseEpargneDetailSerializer

    @action(detail=True, methods=['post'])
    def fermer(self, request, pk=None):

        caisse = self.get_object()
        caisse.fermer(request.user)

        return Response({
            'message': 'Caisse fermée avec succès',
            'caisse': self.get_serializer(caisse).data
        })

    @action(detail=True, methods=['post'])
    def suspendre(self, request, pk=None):

        caisse = self.get_object()
        caisse.suspendre()

        return Response({
            'message': 'Caisse suspendue',
            'caisse': self.get_serializer(caisse).data
        })

    @action(detail=True, methods=['post'])
    def reactiver(self, request, pk=None):

        caisse = self.get_object()
        caisse.reactiver()

        return Response({
            'message': 'Caisse réactivée',
            'caisse': self.get_serializer(caisse).data
        })


class EpargneViewSet(viewsets.ModelViewSet):

    permission_classes = [EpargnePermission]

    def get_queryset(self):

        user = self.request.user

        if user.is_super_admin:
            queryset = Epargne.objects.all()
        elif user.is_admin:
            queryset = Epargne.objects.filter(
                Q(caisse_epargne__association__created_by=user) |
                Q(caisse_epargne__association__gestionnaire=user)
            )
        else:

            queryset = Epargne.objects.filter(
                Q(membre=user) |
                Q(caisse_epargne__type_epargne='COLLECTIVE',
                  caisse_epargne__association__membres=user)
            ).distinct()

        queryset = queryset.select_related(
            'caisse_epargne',
            'membre',
            'valide_par',
            'enregistre_par'
        )

        return queryset

    def get_serializer_class(self):

        if self.action == 'list':
            return EpargneListSerializer
        elif self.action == 'create':
            return EpargneCreateSerializer
        return EpargneDetailSerializer

    def get_permissions(self):

        if self.action == 'valider':
            return [CanValidateEpargne()]
        return super().get_permissions()

    @action(detail=True, methods=['post'], permission_classes=[CanValidateEpargne])
    def valider(self, request, pk=None):

        epargne = self.get_object()
        epargne.valider(request.user)

        return Response({
            'message': 'Épargne validée avec succès',
            'epargne': self.get_serializer(epargne).data
        })

    @action(detail=False, methods=['get'])
    def statistiques(self, request):

        queryset = self.get_queryset()

        caisse_id = request.query_params.get('caisse')
        if caisse_id:
            queryset = queryset.filter(caisse_epargne_id=caisse_id)

        depots = queryset.filter(type_operation='DEPOT')
        retraits = queryset.filter(type_operation='RETRAIT')

        stats = {
            'total_epargnes': queryset.count(),
            'total_depots': depots.count(),
            'total_retraits': retraits.count(),
            'montant_total_depots': depots.aggregate(total=Sum('montant'))['total'] or 0,
            'montant_total_retraits': retraits.aggregate(total=Sum('montant'))['total'] or 0,
            'solde_net': (depots.aggregate(total=Sum('montant'))['total'] or 0) -
                         (retraits.aggregate(total=Sum('montant'))['total'] or 0),
        }

        serializer = EpargneStatsSerializer(stats)
        return Response(serializer.data)