from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta

from .models import Requete
from .serializers import (
    RequeteListSerializer,
    RequeteDetailSerializer,
    RequeteCreateSerializer,
    RequeteUpdateSerializer,
    RequeteReponseSerializer,
    RequeteChangerStatutSerializer,
    RequeteStatsSerializer
)
from .permissions import RequetePermission, CanRespondToRequete


class RequeteViewSet(viewsets.ModelViewSet):

    permission_classes = [RequetePermission]

    def get_queryset(self):

        user = self.request.user

        if user.is_super_admin:

            queryset = Requete.objects.all()
        elif user.is_admin:

            queryset = Requete.objects.filter(
                Q(association__created_by=user) |
                Q(association__gestionnaire=user) |
                Q(gestionnaire=user)
            ).distinct()
        else:

            queryset = Requete.objects.filter(membre=user)

        queryset = queryset.select_related(
            'membre',
            'association',
            'gestionnaire',
            'repondu_par',
            'cloture_par'
        )

        return queryset

    def get_serializer_class(self):

        if self.action == 'list':
            return RequeteListSerializer
        elif self.action == 'create':
            return RequeteCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return RequeteUpdateSerializer
        elif self.action == 'repondre':
            return RequeteReponseSerializer
        elif self.action == 'changer_statut':
            return RequeteChangerStatutSerializer
        return RequeteDetailSerializer

    def get_permissions(self):

        if self.action in ['repondre', 'changer_statut', 'cloturer', 'rejeter']:
            return [CanRespondToRequete()]
        return super().get_permissions()

    @action(detail=False, methods=['get'])
    def mes_requetes(self, request):

        queryset = self.get_queryset().filter(membre=request.user)

        statut = request.query_params.get('statut')
        if statut:
            queryset = queryset.filter(statut=statut)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = RequeteListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = RequeteListSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[CanRespondToRequete])
    def repondre(self, request, pk=None):

        requete = self.get_object()
        serializer = self.get_serializer(
            data=request.data,
            context={'request': request, 'requete': requete}
        )
        serializer.is_valid(raise_exception=True)

        reponse_text = serializer.validated_data['reponse']
        requete.repondre(reponse_text, request.user)

        nouveau_statut = serializer.validated_data.get('changer_statut')
        if nouveau_statut:
            requete.statut = nouveau_statut
            if nouveau_statut == 'RESOLU':
                requete.marquer_resolu(request.user)
            else:
                requete.save()

        return Response({
            'message': 'Réponse ajoutée avec succès',
            'requete': RequeteDetailSerializer(requete, context={'request': request}).data
        })

    @action(detail=True, methods=['post'], permission_classes=[CanRespondToRequete])
    def changer_statut(self, request, pk=None):

        requete = self.get_object()
        serializer = self.get_serializer(
            data=request.data,
            context={'request': request, 'requete': requete}
        )
        serializer.is_valid(raise_exception=True)

        ancien_statut = requete.get_statut_display()
        nouveau_statut = serializer.validated_data['statut']
        commentaire = serializer.validated_data.get('commentaire', '')

        requete.statut = nouveau_statut

        if commentaire:
            message_statut = f"\n\n[Changement de statut de '{ancien_statut}' à '{requete.get_statut_display()}']"
            if requete.reponse:
                requete.reponse += f"{message_statut}\n{commentaire}"
            else:
                requete.reponse = f"{message_statut}\n{commentaire}"

        requete.save()

        return Response({
            'message': f'Statut changé en "{requete.get_statut_display()}"',
            'requete': RequeteDetailSerializer(requete, context={'request': request}).data
        })

    @action(detail=True, methods=['post'], permission_classes=[CanRespondToRequete])
    def cloturer(self, request, pk=None):

        requete = self.get_object()

        if requete.statut == 'CLOTURE':
            return Response(
                {'error': 'Cette requête est déjà clôturée'},
                status=status.HTTP_400_BAD_REQUEST
            )

        requete.cloturer(request.user)

        return Response({
            'message': 'Requête clôturée avec succès',
            'requete': RequeteDetailSerializer(requete, context={'request': request}).data
        })

    @action(detail=True, methods=['post'], permission_classes=[CanRespondToRequete])
    def rejeter(self, request, pk=None):

        requete = self.get_object()
        motif = request.data.get('motif')

        if not motif:
            return Response(
                {'error': 'Le motif du rejet est obligatoire'},
                status=status.HTTP_400_BAD_REQUEST
            )

        requete.rejeter(motif, request.user)

        return Response({
            'message': 'Requête rejetée',
            'requete': RequeteDetailSerializer(requete, context={'request': request}).data
        })

    @action(detail=False, methods=['get'])
    def statistiques(self, request):

        queryset = self.get_queryset()

        association_id = request.query_params.get('association')
        if association_id:
            queryset = queryset.filter(association_id=association_id)

        gestionnaire_id = request.query_params.get('gestionnaire')
        if gestionnaire_id:
            queryset = queryset.filter(gestionnaire_id=gestionnaire_id)

        periode = int(request.query_params.get('periode', 30))
        date_debut = timezone.now() - timedelta(days=periode)
        queryset_periode = queryset.filter(date_requete__gte=date_debut)

        total = queryset.count()

        stats = {
            'total_requetes': total,
            'requetes_en_attente': queryset.filter(statut='EN_ATTENTE').count(),
            'requetes_en_cours': queryset.filter(statut='EN_COURS').count(),
            'requetes_resolues': queryset.filter(statut='RESOLU').count(),
            'requetes_rejetees': queryset.filter(statut='REJETE').count(),
            'requetes_cloturees': queryset.filter(statut='CLOTURE').count(),
        }

        requetes_avec_reponse = queryset.filter(date_reponse__isnull=False)
        if requetes_avec_reponse.exists():
            delais = [r.delai_reponse for r in requetes_avec_reponse]
            stats['delai_moyen_reponse'] = sum(delais) / len(delais)
        else:
            stats['delai_moyen_reponse'] = 0.0

        if total > 0:
            stats['taux_resolution'] = (stats['requetes_resolues'] / total) * 100
        else:
            stats['taux_resolution'] = 0.0

        stats['requetes_par_priorite'] = {
            'BASSE': queryset.filter(priorite='BASSE').count(),
            'NORMALE': queryset.filter(priorite='NORMALE').count(),
            'HAUTE': queryset.filter(priorite='HAUTE').count(),
            'URGENTE': queryset.filter(priorite='URGENTE').count(),
        }

        date_limite = timezone.now() - timedelta(days=7)
        stats['requetes_anciennes_sans_reponse'] = queryset.filter(
            statut='EN_ATTENTE',
            date_requete__lt=date_limite
        ).count()

        serializer = RequeteStatsSerializer(stats)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def en_attente(self, request):

        if not request.user.is_admin:
            return Response(
                {'error': 'Accès réservé aux gestionnaires'},
                status=status.HTTP_403_FORBIDDEN
            )

        queryset = self.get_queryset().filter(statut='EN_ATTENTE').order_by('-date_requete')

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = RequeteListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = RequeteListSerializer(queryset, many=True)
        return Response(serializer.data)

