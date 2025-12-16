from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Count
from django_filters.rest_framework import DjangoFilterBackend

from .models import Candidature
from associations.models import Association
from .serializers import (
    CandidatureListSerializer,
    CandidatureDetailSerializer,
    CandidatureCreateSerializer,
    CandidatureProcessSerializer,
    CandidatureStatsSerializer,
)
from .permissions import (
    IsMemberOrReadOnly,
    CanViewCandidature,
    CanProcessCandidature,
    CanCancelCandidature,
    IsAssociationAdminOrMembre,
)


class CandidatureViewSet(viewsets.ModelViewSet):
    queryset = Candidature.objects.select_related('membre', 'association', 'traite_par').all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['statut', 'association', 'mode_paiement']
    search_fields = ['membre__username', 'membre__email', 'association__denomination']
    ordering_fields = ['date_candidature', 'date_traitement']
    ordering = ['-date_candidature']

    def get_serializer_class(self):
        if self.action == 'list':
            return CandidatureListSerializer
        elif self.action == 'create':
            return CandidatureCreateSerializer
        elif self.action in ['process', 'accepter', 'refuser']:
            return CandidatureProcessSerializer
        return CandidatureDetailSerializer

    def get_queryset(self):

        user = self.request.user

        if user.is_super_admin:

            queryset = Candidature.objects.all()

        elif user.is_admin:

            queryset = Candidature.objects.filter(
                Q(association__created_by=user) |
                Q(association__gestionnaire=user)
            )

        elif user.is_member:

            queryset = Candidature.objects.filter(membre=user)

        else:
            queryset = Candidature.objects.none()

        association_id = self.request.query_params.get('association_id', None)
        if association_id:
            queryset = queryset.filter(association_id=association_id)

        return queryset.select_related('membre', 'association', 'traite_par')

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsMemberOrReadOnly()]
        elif self.action in ['retrieve', 'list']:
            return [IsAuthenticated()]
        elif self.action in ['process', 'accepter', 'refuser']:
            return [IsAuthenticated(), CanProcessCandidature()]
        elif self.action == 'annuler':
            return [IsAuthenticated(), CanCancelCandidature()]
        elif self.action in ['update', 'partial_update', 'destroy']:

            return [IsAuthenticated()]
        return super().get_permissions()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def retrieve(self, request, *args, **kwargs):

        instance = self.get_object()

        if not instance.can_be_viewed_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez voir que vos propres candidatures ou celles de vos associations."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def perform_create(self, serializer):

        serializer.save(membre=self.request.user)

    def update(self, request, *args, **kwargs):

        return Response(
            {"detail": "Utilisez les actions spécifiques : accepter, refuser ou annuler."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )

    def destroy(self, request, *args, **kwargs):

        return Response(
            {"detail": "Utilisez l'action 'annuler' pour annuler une candidature."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED
        )

    @action(detail=True, methods=['post'])
    def process(self, request, pk=None):

        candidature = self.get_object()

        serializer = CandidatureProcessSerializer(
            data=request.data,
            context={'request': request, 'instance': candidature}
        )

        if serializer.is_valid():
            action = serializer.validated_data['action']
            commentaire = serializer.validated_data.get('commentaire_admin', '')

            try:
                if action == 'ACCEPTER':
                    candidature.accepter(request.user, commentaire)
                    message = f"Candidature acceptée avec succès. {candidature.membre.get_full_name()} a été ajouté automatiquement aux membres."
                else:
                    candidature.refuser(request.user, commentaire)
                    message = "Candidature refusée"

                return Response(
                    {
                        "detail": message,
                        "candidature": CandidatureDetailSerializer(candidature, context={'request': request}).data
                    },
                    status=status.HTTP_200_OK
                )
            except Exception as e:
                return Response(
                    {"detail": str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def accepter(self, request, pk=None):

        candidature = self.get_object()

        if not candidature.can_be_processed_by(request.user):
            return Response(
                {"detail": "Seul l'admin de l'association (créateur ou gestionnaire) peut accepter cette candidature."},
                status=status.HTTP_403_FORBIDDEN
            )

        commentaire = request.data.get('commentaire_admin', '')

        try:
            candidature.accepter(request.user, commentaire)
            return Response(
                {
                    "detail": f"Candidature acceptée avec succès. {candidature.membre.get_full_name()} a été ajouté automatiquement aux membres de l'association.",
                    "candidature": CandidatureDetailSerializer(candidature, context={'request': request}).data
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def refuser(self, request, pk=None):

        candidature = self.get_object()

        if not candidature.can_be_processed_by(request.user):
            return Response(
                {"detail": "Seul l'admin de l'association (créateur ou gestionnaire) peut refuser cette candidature."},
                status=status.HTTP_403_FORBIDDEN
            )

        commentaire = request.data.get('commentaire_admin', '')

        try:
            candidature.refuser(request.user, commentaire)
            return Response(
                {
                    "detail": "Candidature refusée",
                    "candidature": CandidatureDetailSerializer(candidature, context={'request': request}).data
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def annuler(self, request, pk=None):

        candidature = self.get_object()

        if not candidature.can_be_cancelled_by(request.user):
            return Response(
                {"detail": "Vous ne pouvez annuler que vos propres candidatures en attente."},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            candidature.annuler()
            return Response(
                {
                    "detail": "Candidature annulée avec succès",
                    "candidature": CandidatureDetailSerializer(candidature, context={'request': request}).data
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def mes_candidatures(self, request):

        if not request.user.is_member:
            return Response(
                {"detail": "Cette action est réservée aux membres."},
                status=status.HTTP_403_FORBIDDEN
            )

        queryset = self.filter_queryset(
            Candidature.objects.filter(membre=request.user)
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = CandidatureListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = CandidatureListSerializer(queryset, many=True, context={'request': request})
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

        can_view = (
                request.user.is_super_admin or
                association.created_by == request.user or
                (hasattr(association, 'gestionnaire') and association.gestionnaire == request.user)
        )

        if not can_view:
            return Response(
                {"detail": "Vous ne pouvez voir que les candidatures de vos propres associations."},
                status=status.HTTP_403_FORBIDDEN
            )

        queryset = self.filter_queryset(
            Candidature.objects.filter(association=association)
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = CandidatureListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)

        serializer = CandidatureListSerializer(queryset, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):

        user = request.user
        association_id = request.query_params.get('association_id')

        if association_id:

            try:
                association = Association.objects.get(id=association_id)

                can_view = (
                        user.is_super_admin or
                        association.created_by == user or
                        (hasattr(association, 'gestionnaire') and association.gestionnaire == user)
                )

                if not can_view:
                    return Response(
                        {"detail": "Vous ne pouvez voir que les stats de vos associations."},
                        status=status.HTTP_403_FORBIDDEN
                    )

                queryset = Candidature.objects.filter(association=association)
            except Association.DoesNotExist:
                return Response(
                    {"detail": "Association non trouvée."},
                    status=status.HTTP_404_NOT_FOUND
                )

        elif user.is_super_admin:

            queryset = Candidature.objects.all()

        elif user.is_admin:

            queryset = Candidature.objects.filter(
                Q(association__created_by=user) |
                Q(association__gestionnaire=user)
            )

        elif user.is_member:

            queryset = Candidature.objects.filter(membre=user)

        else:
            queryset = Candidature.objects.none()

        stats = {
            'total_candidatures': queryset.count(),
            'en_attente': queryset.filter(statut='EN_ATTENTE').count(),
            'acceptees': queryset.filter(statut='ACCEPTEE').count(),
            'refusees': queryset.filter(statut='REFUSEE').count(),
            'annulees': queryset.filter(statut='ANNULEE').count(),
        }

        serializer = CandidatureStatsSerializer(stats)
        return Response(serializer.data)