from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Sum
from django_filters.rest_framework import DjangoFilterBackend
from dateutil.relativedelta import relativedelta
from datetime import date

from .models import Beneficiaire
from tontines.models import Tontine
from .serializers import (
    BeneficiaireListSerializer,
    BeneficiaireDetailSerializer,
    BeneficiaireCreateSerializer,
    BeneficiaireUpdateSerializer,
    BeneficiaireStatsSerializer,
)
from .permissions import CanViewBeneficiaire, CanModifyBeneficiaire, CanCreateBeneficiaire


class BeneficiaireViewSet(viewsets.ModelViewSet):

    queryset = Beneficiaire.objects.select_related('tontine', 'membre', 'attribue_par').all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['tontine', 'membre', 'mois', 'annee', 'est_paye']
    search_fields = ['membre__username', 'membre__email', 'tontine__denomination']
    ordering_fields = ['date_reception', 'montant_recu', 'mois', 'annee', 'ordre']
    ordering = ['-annee', '-mois', 'ordre']

    def get_serializer_class(self):
        if self.action == 'list':
            return BeneficiaireListSerializer
        elif self.action == 'create':
            return BeneficiaireCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return BeneficiaireUpdateSerializer
        return BeneficiaireDetailSerializer

    def get_queryset(self):

        user = self.request.user

        if user.is_super_admin:
            queryset = Beneficiaire.objects.all()
        elif user.is_admin:

            queryset = Beneficiaire.objects.filter(
                Q(tontine__association__created_by=user) |
                Q(tontine__association__gestionnaire=user)
            )
        elif user.is_member:

            queryset = Beneficiaire.objects.filter(
                Q(membre=user) |
                Q(tontine__membres=user)
            ).distinct()
        else:
            queryset = Beneficiaire.objects.none()

        tontine_id = self.request.query_params.get('tontine_id')
        if tontine_id:
            queryset = queryset.filter(tontine_id=tontine_id)

        return queryset.select_related('tontine', 'membre', 'attribue_par')

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), CanCreateBeneficiaire()]
        elif self.action == 'retrieve':
            return [IsAuthenticated(), CanViewBeneficiaire()]
        elif self.action in ['update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), CanModifyBeneficiaire()]
        return super().get_permissions()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()

        if not instance.can_be_viewed_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez voir que vos propres bénéfices ou ceux de vos tontines."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        if not instance.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez supprimer que les bénéficiaires de vos propres tontines."},
                status=status.HTTP_403_FORBIDDEN
            )

        self.perform_destroy(instance)
        return Response(
            {"detail": "Bénéficiaire supprimé avec succès."},
            status=status.HTTP_204_NO_CONTENT
        )

    def _get_next_periode_date(self, current_date, periodicite):

        if periodicite == 'QUOTIDIENNE':
            return current_date + relativedelta(days=1)
        elif periodicite == 'HEBDOMADAIRE':
            return current_date + relativedelta(weeks=1)
        elif periodicite == 'BIMENSUELLE':
            return current_date + relativedelta(weeks=2)
        elif periodicite == 'MENSUELLE':
            return current_date + relativedelta(months=1)
        elif periodicite == 'BIMESTRIELLE':
            return current_date + relativedelta(months=2)
        elif periodicite == 'TRIMESTRIELLE':
            return current_date + relativedelta(months=3)
        elif periodicite == 'SEMESTRIELLE':
            return current_date + relativedelta(months=6)
        elif periodicite == 'ANNUELLE':
            return current_date + relativedelta(years=1)

        return current_date + relativedelta(months=1)

    @action(detail=False, methods=['get'])
    def prochaine_periode(self, request):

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
                {"detail": "Vous ne pouvez gérer que vos propres tontines."},
                status=status.HTTP_403_FORBIDDEN
            )

        dernier_beneficiaire = Beneficiaire.objects.filter(
            tontine=tontine
        ).order_by('-annee', '-mois').first()

        if dernier_beneficiaire:

            date_derniere = date(
                dernier_beneficiaire.annee,
                dernier_beneficiaire.mois,
                tontine.date_debut.day
            )
            prochaine_date = self._get_next_periode_date(date_derniere, tontine.periodicite)
        else:

            prochaine_date = self._get_next_periode_date(tontine.date_debut, tontine.periodicite)

        if prochaine_date > tontine.date_fin:
            return Response(
                {
                    "detail": "Tous les bénéficiaires ont été attribués. La tontine est terminée.",
                    "prochaine_periode": None
                },
                status=status.HTTP_200_OK
            )

        nombre_beneficiaires = Beneficiaire.objects.filter(tontine=tontine).count()

        from souscriptions.models import Souscription
        total_parts = sum(
            s.nombre_parts for s in Souscription.objects.filter(
                tontine=tontine,
                est_actif=True
            )
        )

        return Response({
            "tontine_id": tontine.id,
            "tontine_denomination": tontine.denomination,
            "periodicite": tontine.get_periodicite_display(),
            "date_debut": tontine.date_debut.strftime("%d/%m/%Y"),
            "date_fin": tontine.date_fin.strftime("%d/%m/%Y"),
            "prochaine_periode": {
                "numero": nombre_beneficiaires + 1,
                "mois": prochaine_date.month,
                "annee": prochaine_date.year,
                "date_reception": prochaine_date.strftime("%Y-%m-%d"),
                "date_reception_format": prochaine_date.strftime("%d/%m/%Y"),
            },
            "progression": {
                "beneficiaires_attribues": nombre_beneficiaires,
                "total_parts": total_parts,
                "pourcentage": round((nombre_beneficiaires / total_parts * 100) if total_parts > 0 else 0, 2)
            }
        })

    @action(detail=True, methods=['post'])
    def marquer_paye(self, request, pk=None):

        beneficiaire = self.get_object()

        if not beneficiaire.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez modifier que les bénéficiaires de vos propres tontines."},
                status=status.HTTP_403_FORBIDDEN
            )

        if beneficiaire.est_paye:
            return Response(
                {"detail": "Ce bénéfice est déjà marqué comme payé."},
                status=status.HTTP_400_BAD_REQUEST
            )

        beneficiaire.marquer_comme_paye()

        return Response(
            {
                "detail": "Bénéfice marqué comme payé avec succès.",
                "beneficiaire": BeneficiaireDetailSerializer(beneficiaire, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['get'])
    def mes_benefices(self, request):

        if not request.user.is_member:
            return Response(
                {"detail": "Cette action est réservée aux membres."},
                status=status.HTTP_403_FORBIDDEN
            )

        queryset = self.filter_queryset(
            Beneficiaire.objects.filter(membre=request.user)
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = BeneficiaireListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = BeneficiaireListSerializer(queryset, many=True, context={'request': request})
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
                tontine.can_be_modified_by(request.user) or
                tontine.membres.filter(id=request.user.id).exists()
        )

        if not can_view:
            return Response(
                {"detail": "Vous ne pouvez voir que les bénéficiaires de vos propres tontines."},
                status=status.HTTP_403_FORBIDDEN
            )

        queryset = self.filter_queryset(
            Beneficiaire.objects.filter(tontine=tontine)
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = BeneficiaireListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = BeneficiaireListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_periode(self, request):

        mois = request.query_params.get('mois')
        annee = request.query_params.get('annee')

        if not mois or not annee:
            return Response(
                {"detail": "Les paramètres 'mois' et 'annee' sont requis."},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = self.get_queryset().filter(mois=mois, annee=annee)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = BeneficiaireListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = BeneficiaireListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):

        user = request.user
        tontine_id = request.query_params.get('tontine_id')

        if tontine_id:
            queryset = Beneficiaire.objects.filter(tontine_id=tontine_id)
        elif user.is_super_admin:
            queryset = Beneficiaire.objects.all()
        elif user.is_admin:
            queryset = Beneficiaire.objects.filter(
                Q(tontine__association__created_by=user) |
                Q(tontine__association__gestionnaire=user)
            )
        elif user.is_member:
            queryset = Beneficiaire.objects.filter(membre=user)
        else:
            queryset = Beneficiaire.objects.none()

        beneficiaires_payes = queryset.filter(est_paye=True)
        beneficiaires_non_payes = queryset.filter(est_paye=False)

        stats = {
            'total_beneficiaires': queryset.count(),
            'beneficiaires_payes': beneficiaires_payes.count(),
            'beneficiaires_non_payes': beneficiaires_non_payes.count(),
            'montant_total_distribue': queryset.aggregate(total=Sum('montant_recu'))['total'] or 0,
            'montant_paye': beneficiaires_payes.aggregate(total=Sum('montant_recu'))['total'] or 0,
            'montant_non_paye': beneficiaires_non_payes.aggregate(total=Sum('montant_recu'))['total'] or 0,
        }

        serializer = BeneficiaireStatsSerializer(stats)
        return Response(serializer.data)