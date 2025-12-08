from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Sum

from .models import Tontine
from souscriptions.models import Souscription
from candidatures.models import Candidature
from accounts.serializers import UserSerializer


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_tontine_members(request, tontine_id):

    try:
        tontine = Tontine.objects.get(id=tontine_id)
    except Tontine.DoesNotExist:
        return Response(
            {"detail": "Tontine non trouvée."},
            status=status.HTTP_404_NOT_FOUND
        )

    can_view = False

    if request.user.is_super_admin or tontine.association.created_by == request.user:
        can_view = True
    elif request.user.is_member:

        try:
            Souscription.objects.get(
                membre=request.user,
                tontine=tontine,
                est_actif=True
            )
            can_view = True
        except Souscription.DoesNotExist:
            pass

    if not can_view:
        return Response(
            {"detail": "Vous n'avez pas accès à la liste des membres de cette tontine."},
            status=status.HTTP_403_FORBIDDEN
        )

    souscriptions = Souscription.objects.filter(
        tontine=tontine,
        est_actif=True
    ).select_related('membre')

    membres_ids = set(souscriptions.values_list('membre_id', flat=True))

    membres_data = []
    for membre_id in membres_ids:
        membre_souscriptions = souscriptions.filter(membre_id=membre_id)
        membre = membre_souscriptions.first().membre

        total_parts = sum(s.nombre_parts for s in membre_souscriptions)

        membres_data.append({
            'membre': UserSerializer(membre).data,
            'nombre_souscriptions': membre_souscriptions.count(),
            'total_parts': total_parts,
            'montant_total_cotisation': total_parts * tontine.montant_cotisation,
            'souscriptions': [
                {
                    'id': s.id,
                    'nom_souscription': s.nom_souscription,
                    'nombre_parts': s.nombre_parts,
                    'montant_cotisation': s.nombre_parts * tontine.montant_cotisation,
                }
                for s in membre_souscriptions
            ]
        })

    return Response({
        'tontine': {
            'id': tontine.id,
            'denomination': tontine.denomination,
            'montant_cotisation': tontine.montant_cotisation
        },
        'total_membres': len(membres_ids),
        'total_souscriptions': souscriptions.count(),
        'total_parts': sum(s.nombre_parts for s in souscriptions),
        'membres': membres_data
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def tontine_members_stats(request, tontine_id):

    try:
        tontine = Tontine.objects.get(id=tontine_id)
    except Tontine.DoesNotExist:
        return Response(
            {"detail": "Tontine non trouvée."},
            status=status.HTTP_404_NOT_FOUND
        )

    # Vérifie les permissions
    if not (request.user.is_super_admin or tontine.association.created_by == request.user):
        return Response(
            {"detail": "Seul l'admin de l'association peut voir ces statistiques."},
            status=status.HTTP_403_FORBIDDEN
        )

    souscriptions = Souscription.objects.filter(tontine=tontine)
    souscriptions_actives = souscriptions.filter(est_actif=True)

    total_parts = souscriptions_actives.aggregate(total=Sum('nombre_parts'))['total'] or 0

    stats = {
        'total_souscriptions': souscriptions.count(),
        'souscriptions_actives': souscriptions_actives.count(),
        'membres_uniques': souscriptions_actives.values('membre').distinct().count(),
        'total_parts': total_parts,
        'montant_total_cotisations': total_parts * tontine.montant_cotisation,
    }

    return Response(stats)