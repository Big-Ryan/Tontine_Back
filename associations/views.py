from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.contrib.auth import get_user_model

from .models import Association
from .serializers import (
    AssociationListSerializer,
    AssociationDetailSerializer,
    AssociationCreateSerializer,
    AssociationUpdateSerializer,
    AssociationStatusSerializer,
    AssignGestionnaireSerializer,
    MemberActionSerializer,
)
from .permissions import (
    IsCreatorOrReadOnly,
    IsSuperAdminOnly, CanModifyAssociation,
)

User = get_user_model()


class AssociationViewSet(viewsets.ModelViewSet):
    queryset = Association.objects.all()
    permission_classes = [IsAuthenticated, IsCreatorOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['statut', 'created_by', 'gestionnaire']
    search_fields = ['denomination', 'compte_om', 'compte_momo', 'compte_bancaire']
    ordering_fields = ['denomination', 'date_creation', 'created_at', 'frais_inscription']
    ordering = ['-created_at']

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAuthenticated()]

        if self.action == 'create':
            return [IsAuthenticated(), IsSuperAdminOnly()]

        if self.action in ['activate', 'deactivate', 'suspend', 'change_status']:
            return [IsAuthenticated(), CanModifyAssociation()]

        return [IsAuthenticated()]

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

        if user.is_super_admin:
            my_associations = self.request.query_params.get('my_associations', None)
            if my_associations == 'true':
                queryset = queryset.filter(created_by=user)
            return queryset

        if user.is_admin:
            if hasattr(user, 'association_geree') and user.association_geree:
                queryset = queryset.filter(id=user.association_geree.id)
            else:
                queryset = queryset.none()
            return queryset

        if user.is_member:
            queryset = queryset.filter(membres=user, statut='ACTIVE')
            return queryset

        return queryset

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def perform_create(self, serializer):

        serializer.save(created_by=self.request.user)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()

        if not request.user.is_super_admin or instance.created_by != request.user:
            return Response(
                {"detail": "Seul le Super Administrateur créateur peut supprimer cette association."},
                status=status.HTTP_403_FORBIDDEN
            )

        self.perform_destroy(instance)
        return Response(
            {"detail": "Association supprimée avec succès."},
            status=status.HTTP_204_NO_CONTENT
        )

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def assign_gestionnaire(self, request, pk=None):


        association = self.get_object()

        if not request.user.is_super_admin or association.created_by != request.user:
            return Response(
                {"detail": "Seul le Super Administrateur créateur peut assigner un gestionnaire."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = AssignGestionnaireSerializer(data=request.data)

        if serializer.is_valid():
            gestionnaire = User.objects.get(id=serializer.validated_data['gestionnaire_id'])
            association.gestionnaire = gestionnaire
            association.save()

            return Response(
                {
                    "detail": f"Gestionnaire assigné avec succès: {gestionnaire.get_full_name()}",
                    "association": AssociationDetailSerializer(association, context={'request': request}).data
                },
                status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def remove_gestionnaire(self, request, pk=None):


        association = self.get_object()

        if not request.user.is_super_admin or association.created_by != request.user:
            return Response(
                {"detail": "Seul le Super Administrateur créateur peut retirer le gestionnaire."},
                status=status.HTTP_403_FORBIDDEN
            )

        if not association.gestionnaire:
            return Response(
                {"detail": "Cette association n'a pas de gestionnaire assigné."},
                status=status.HTTP_400_BAD_REQUEST
            )

        old_gestionnaire_name = association.gestionnaire.get_full_name()
        association.gestionnaire = None
        association.save()

        return Response(
            {
                "detail": f"Gestionnaire {old_gestionnaire_name} retiré avec succès.",
                "association": AssociationDetailSerializer(association, context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def add_member(self, request, pk=None):


        association = self.get_object()

        if not association.can_manage_members(request.user):
            return Response(
                {"detail": "Vous n'avez pas les droits pour gérer les membres de cette association."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = MemberActionSerializer(data=request.data)

        if serializer.is_valid():
            membre = User.objects.get(id=serializer.validated_data['membre_id'])

            if association.membres.filter(id=membre.id).exists():
                return Response(
                    {"detail": "Cet utilisateur est déjà membre de cette association."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            association.add_member(membre)

            return Response(
                {
                    "detail": f"Membre {membre.get_full_name()} ajouté avec succès.",
                    "total_membres": association.membres.count()
                },
                status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def remove_member(self, request, pk=None):


        association = self.get_object()

        if not association.can_manage_members(request.user):
            return Response(
                {"detail": "Vous n'avez pas les droits pour gérer les membres de cette association."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = MemberActionSerializer(data=request.data)

        if serializer.is_valid():
            membre = User.objects.get(id=serializer.validated_data['membre_id'])

            if not association.membres.filter(id=membre.id).exists():
                return Response(
                    {"detail": "Cet utilisateur n'est pas membre de cette association."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            association.remove_member(membre)

            return Response(
                {
                    "detail": f"Membre {membre.get_full_name()} retiré avec succès.",
                    "total_membres": association.membres.count()
                },
                status=status.HTTP_200_OK
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def members(self, request, pk=None):


        association = self.get_object()

        can_view = (
                request.user.is_super_admin or
                (association.gestionnaire and request.user == association.gestionnaire) or
                association.membres.filter(id=request.user.id).exists()
        )

        if not can_view:
            return Response(
                {"detail": "Vous n'avez pas accès à la liste des membres de cette association."},
                status=status.HTTP_403_FORBIDDEN
            )

        membres = association.membres.all()

        from accounts.serializers import UserSerializer
        serializer = UserSerializer(membres, many=True)

        return Response({
            'association': {
                'id': association.id,
                'denomination': association.denomination
            },
            'total_membres': membres.count(),
            'membres': serializer.data
        })

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, CanModifyAssociation])
    def change_status(self, request, pk=None):
        association = self.get_object()

        if not association.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous n'avez pas les droits pour modifier le statut."},
                status=status.HTTP_403_FORBIDDEN
            )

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

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, CanModifyAssociation])
    def activate(self, request, pk=None):
        association = self.get_object()

        if not association.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous n'avez pas les droits pour activer cette association."},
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

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, CanModifyAssociation])
    def deactivate(self, request, pk=None):
        association = self.get_object()

        if not association.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous n'avez pas les droits pour désactiver cette association."},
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

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, CanModifyAssociation])
    def suspend(self, request, pk=None):
        association = self.get_object()

        if not association.can_be_modified_by(request.user):
            return Response(
                {"detail": "Vous n'avez pas les droits pour suspendre cette association."},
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


        user = request.user

        if user.is_super_admin:
            queryset = self.filter_queryset(
                Association.objects.filter(created_by=user)
            )
        elif user.is_admin:
            if hasattr(user, 'association_geree') and user.association_geree:
                queryset = Association.objects.filter(id=user.association_geree.id)
            else:
                queryset = Association.objects.none()
        elif user.is_member:
            queryset = self.filter_queryset(
                Association.objects.filter(membres=user)
            )
        else:
            return Response(
                {"detail": "Aucune association trouvée."},
                status=status.HTTP_404_NOT_FOUND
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

        if user.is_super_admin:
            my_total = Association.objects.filter(created_by=user).count()
            my_active = Association.objects.filter(created_by=user, statut='ACTIVE').count()

            stats['my_associations'] = {
                'total': my_total,
                'active': my_active,
            }
        elif user.is_admin:
            if hasattr(user, 'association_geree') and user.association_geree:
                association = user.association_geree
                stats['my_association'] = {
                    'id': association.id,
                    'denomination': association.denomination,
                    'statut': association.statut,
                    'total_membres': association.membres.count(),
                }

        return Response(stats)