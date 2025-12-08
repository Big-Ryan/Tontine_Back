from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Count, Q

from .models import Association
from candidatures.models import Candidature
from accounts.serializers import UserSerializer


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_association_members(request, association_id):

    try:
        association = Association.objects.get(id=association_id)
    except Association.DoesNotExist:
        return Response(
            {"detail": "Association non trouvée."},
            status=status.HTTP_404_NOT_FOUND
        )

    can_view = False

    if request.user.is_super_admin or association.created_by == request.user:
        can_view = True
    elif request.user.is_member:

        try:
            Candidature.objects.get(
                membre=request.user,
                association=association,
                statut='ACCEPTEE'
            )
            can_view = True
        except Candidature.DoesNotExist:
            pass

    if not can_view:
        return Response(
            {"detail": "Vous n'avez pas accès à la liste des membres de cette association."},
            status=status.HTTP_403_FORBIDDEN
        )

    candidatures_acceptees = Candidature.objects.filter(
        association=association,
        statut='ACCEPTEE'
    ).select_related('membre')

    membres = [candidature.membre for candidature in candidatures_acceptees]

    serializer = UserSerializer(membres, many=True)

    return Response({
        'association': {
            'id': association.id,
            'denomination': association.denomination
        },
        'total_membres': len(membres),
        'membres': serializer.data
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def association_members_stats(request, association_id):

    try:
        association = Association.objects.get(id=association_id)
    except Association.DoesNotExist:
        return Response(
            {"detail": "Association non trouvée."},
            status=status.HTTP_404_NOT_FOUND
        )

    if not (request.user.is_super_admin or association.created_by == request.user):
        return Response(
            {"detail": "Seul l'admin de l'association peut voir ces statistiques."},
            status=status.HTTP_403_FORBIDDEN
        )

    stats = {
        'total_candidatures': Candidature.objects.filter(association=association).count(),
        'membres_acceptes': Candidature.objects.filter(
            association=association,
            statut='ACCEPTEE'
        ).count(),
        'candidatures_en_attente': Candidature.objects.filter(
            association=association,
            statut='EN_ATTENTE'
        ).count(),
        'total_tontines': association.tontines.count(),
        'tontines_actives': association.tontines.filter(
            est_active=True,
            est_bloquee=False
        ).count(),
    }

    return Response(stats)