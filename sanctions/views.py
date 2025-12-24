from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Sum
from django_filters.rest_framework import DjangoFilterBackend

from .models import Sanction
from tontines.models import Tontine
from .serializers import (
    SanctionListSerializer,
    SanctionDetailSerializer,
    SanctionCreateSerializer,
    SanctionStatsSerializer,
)
from .permissions import CanViewSanction, CanModifySanction


class SanctionViewSet(viewsets.ModelViewSet):

    queryset = Sanction.objects.select_related('tontine', 'membre', 'attribuee_par').all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['tontine', 'membre', 'type_sanction', 'est_payee']
    search_fields = ['membre__username', 'membre__email', 'motif']
    ordering_fields = ['date_sanction', 'montant_sanction']
    ordering = ['-date_sanction']

    def get_serializer_class(self):
        if self.action == 'list':
            return SanctionListSerializer
        elif self.action == 'create':
            return SanctionCreateSerializer
        return SanctionDetailSerializer

    def get_queryset(self):

        user = self.request.user

        if user.is_super_admin:
            queryset = Sanction.objects.all()
        elif user.is_admin:

            queryset = Sanction.objects.filter(
                Q(tontine__association__created_by=user) |
                Q(tontine__association__gestionnaire=user)
            )
        elif user.is_member:

            queryset = Sanction.objects.filter(membre=user)
        else:
            queryset = Sanction.objects.none()

        tontine_id = self.request.query_params.get('tontine_id')
        if tontine_id:
            queryset = queryset.filter(tontine_id=tontine_id)

        return queryset.select_related('tontine', 'membre', 'attribuee_par')

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), CanModifySanction()]
        elif self.action in ['retrieve']:
            return [IsAuthenticated(), CanViewSanction()]
        elif self.action in ['update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModifySanction()]
        return super().get_permissions()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()

        if not instance.can_be_viewed_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez voir que vos propres sanctions ou celles de vos tontines."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        if not instance.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez supprimer que les sanctions de vos propres tontines."},
                status=status.HTTP_403_FORBIDDEN
            )

        self.perform_destroy(instance)
        return Response(
            {"detail": "Sanction supprimée avec succès."},
            status=status.HTTP_204_NO_CONTENT
        )

    @action(detail=True, methods=['post'])
    def marquer_payee(self, request, pk=None):

        sanction = self.get_object()

        if not sanction.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez modifier que les sanctions de vos propres tontines."},
                status=status.HTTP_403_FORBIDDEN
            )

        if sanction.est_payee:
            return Response(
                {"detail": "Cette sanction est déjà marquée comme payée."},
                status=status.HTTP_400_BAD_REQUEST
            )

        sanction.marquer_comme_payee()

        return Response(
            {
                "detail": "Sanction marquée comme payée avec succès.",
                "sanction": SanctionDetailSerializer(sanction, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['get'])
    def mes_sanctions(self, request):

        if not request.user.is_member:
            return Response(
                {"detail": "Cette action est réservée aux membres."},
                status=status.HTTP_403_FORBIDDEN
            )

        queryset = self.filter_queryset(
            Sanction.objects.filter(membre=request.user)
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = SanctionListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = SanctionListSerializer(queryset, many=True, context={'request': request})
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

        can_view = (
            request.user.is_super_admin or
            tontine.can_be_modified_by(request.user)
        )

        if not can_view:
            return Response(
                {"detail": "Vous ne pouvez voir que les sanctions de vos propres tontines."},
                status=status.HTTP_403_FORBIDDEN
            )

        queryset = self.filter_queryset(
            Sanction.objects.filter(tontine=tontine)
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = SanctionListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = SanctionListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):

        user = request.user
        tontine_id = request.query_params.get('tontine_id')

        if tontine_id:
            queryset = Sanction.objects.filter(tontine_id=tontine_id)
        elif user.is_super_admin:
            queryset = Sanction.objects.all()
        elif user.is_admin:
            queryset = Sanction.objects.filter(
                Q(tontine__association__created_by=user) |
                Q(tontine__association__gestionnaire=user)
            )
        elif user.is_member:
            queryset = Sanction.objects.filter(membre=user)
        else:
            queryset = Sanction.objects.none()

        sanctions_payees = queryset.filter(est_payee=True)
        sanctions_impayees = queryset.filter(est_payee=False)

        stats = {
            'total_sanctions': queryset.count(),
            'sanctions_payees': sanctions_payees.count(),
            'sanctions_impayees': sanctions_impayees.count(),
            'montant_total_sanctions': queryset.aggregate(total=Sum('montant_sanction'))['total'] or 0,
            'montant_paye': sanctions_payees.aggregate(total=Sum('montant_sanction'))['total'] or 0,
            'montant_impaye': sanctions_impayees.aggregate(total=Sum('montant_sanction'))['total'] or 0,
        }

        serializer = SanctionStatsSerializer(stats)
        return Response(serializer.data)
