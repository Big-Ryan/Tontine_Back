from datetime import date
from dateutil.relativedelta import relativedelta
from django.utils import timezone
from django.db import models
from decimal import Decimal

from .models import Cotisation, CotisationManquante
from souscriptions.models import Souscription
from beneficiaires.models import Beneficiaire
from sanctions.models import Sanction


def get_premiere_periode_date(tontine):

    periodicite_mapping = {
        'QUOTIDIENNE': relativedelta(days=1),
        'HEBDOMADAIRE': relativedelta(weeks=1),
        'BIMENSUELLE': relativedelta(weeks=2),
        'MENSUELLE': relativedelta(months=1),
        'BIMESTRIELLE': relativedelta(months=2),
        'TRIMESTRIELLE': relativedelta(months=3),
        'SEMESTRIELLE': relativedelta(months=6),
        'ANNUELLE': relativedelta(years=1),
    }
    delta = periodicite_mapping.get(tontine.periodicite, relativedelta(months=1))
    return tontine.date_debut + delta


def get_date_limite_periode(tontine, mois, annee):

    jour_debut = tontine.date_debut.day

    try:
        date_limite = date(annee, mois, jour_debut)
    except ValueError:

        if mois == 2:
            if annee % 4 == 0 and (annee % 100 != 0 or annee % 400 == 0):
                date_limite = date(annee, mois, 29)
            else:
                date_limite = date(annee, mois, 28)
        elif mois in [4, 6, 9, 11]:
            date_limite = date(annee, mois, 30)
        else:
            date_limite = date(annee, mois, 31)

    return date_limite


def get_liste_periodes(tontine):

    periodes = []
    premiere_periode = get_premiere_periode_date(tontine)
    date_actuelle = premiere_periode
    numero_periode = 1

    periodicite_mapping = {
        'QUOTIDIENNE': relativedelta(days=1),
        'HEBDOMADAIRE': relativedelta(weeks=1),
        'BIMENSUELLE': relativedelta(weeks=2),
        'MENSUELLE': relativedelta(months=1),
        'BIMESTRIELLE': relativedelta(months=2),
        'TRIMESTRIELLE': relativedelta(months=3),
        'SEMESTRIELLE': relativedelta(months=6),
        'ANNUELLE': relativedelta(years=1),
    }

    delta = periodicite_mapping.get(tontine.periodicite, relativedelta(months=1))

    while date_actuelle <= tontine.date_fin:
        periodes.append({
            'mois': date_actuelle.month,
            'annee': date_actuelle.year,
            'numero_periode': numero_periode,
            'date_limite': date_actuelle,
        })

        date_actuelle += delta
        numero_periode += 1

    return periodes


def verifier_cotisations_manquantes(tontine):

    aujourd_hui = timezone.now().date()
    cotisations_manquantes = []

    souscriptions = Souscription.objects.filter(
        tontine=tontine,
        est_actif=True
    ).select_related('membre')

    periodes = get_liste_periodes(tontine)

    for souscription in souscriptions:
        for periode in periodes:
            mois = periode['mois']
            annee = periode['annee']
            numero_periode = periode['numero_periode']
            date_limite = periode['date_limite']

            if date_limite > aujourd_hui:
                continue

            cotisation_existe = Cotisation.objects.filter(
                tontine=tontine,
                membre=souscription.membre,
                souscription=souscription,
                mois=mois,
                annee=annee
            ).exists()

            if not cotisation_existe:

                manquante_existe = CotisationManquante.objects.filter(
                    tontine=tontine,
                    membre=souscription.membre,
                    souscription=souscription,
                    mois=mois,
                    annee=annee
                ).exists()

                if not manquante_existe:

                    montant_du = souscription.nombre_parts * tontine.montant_cotisation

                    cotisation_manquante = CotisationManquante.objects.create(
                        tontine=tontine,
                        membre=souscription.membre,
                        souscription=souscription,
                        mois=mois,
                        annee=annee,
                        numero_periode=numero_periode,
                        montant_du=montant_du,
                        date_limite_depassee=date_limite
                    )

                    est_beneficiaire = Beneficiaire.objects.filter(
                        tontine=tontine,
                        membre=souscription.membre,
                        mois=mois,
                        annee=annee
                    ).exists()

                    sanction = generer_sanction_manquement(
                        cotisation_manquante,
                        est_beneficiaire
                    )

                    if sanction:
                        cotisation_manquante.sanction_generee = sanction
                        cotisation_manquante.save(update_fields=['sanction_generee'])

                    cotisations_manquantes.append(cotisation_manquante)

    return cotisations_manquantes


def generer_sanction_manquement(cotisation_manquante, est_beneficiaire):

    tontine = cotisation_manquante.tontine

    sanction_existe = Sanction.objects.filter(
        tontine=tontine,
        membre=cotisation_manquante.membre,
        type_sanction='AUTOMATIQUE',
        motif__contains=f"{cotisation_manquante.mois:02d}/{cotisation_manquante.annee}"
    ).exists()

    if sanction_existe:
        return None

    if est_beneficiaire:

        montant_sanction = tontine.sanction_beneficiee or (tontine.sanction_non_beneficiee * 2)
        motif = (
            f"Cotisation non payée pour la période {cotisation_manquante.mois:02d}/{cotisation_manquante.annee} - "
            f"Période de bénéfice (Sanction doublée)"
        )
    else:

        montant_sanction = tontine.sanction_non_beneficiee
        motif = (
            f"Cotisation non payée pour la période {cotisation_manquante.mois:02d}/{cotisation_manquante.annee}"
        )

    if not montant_sanction or montant_sanction <= 0:
        return None

    sanction = Sanction.objects.create(
        tontine=tontine,
        membre=cotisation_manquante.membre,
        type_sanction='AUTOMATIQUE',
        motif=motif,
        montant_sanction=montant_sanction,
        date_sanction=timezone.now(),
        attribuee_par=None  # Sanction automatique
    )

    return sanction


def get_statut_membre_tontine(membre, tontine):

    cotisations_payees = Cotisation.objects.filter(
        tontine=tontine,
        membre=membre,
        est_payee=True
    ).count()

    cotisations_manquantes = CotisationManquante.objects.filter(
        tontine=tontine,
        membre=membre,
        est_reglee=False
    ).count()

    montant_total = Cotisation.objects.filter(
        tontine=tontine,
        membre=membre,
        est_payee=True
    ).aggregate(
        total=models.Sum('montant')
    )['total'] or Decimal('0.00')

    montant_du = CotisationManquante.objects.filter(
        tontine=tontine,
        membre=membre,
        est_reglee=False
    ).aggregate(
        total=models.Sum('montant_du')
    )['total'] or Decimal('0.00')

    sanctions_non_payees = Sanction.objects.filter(
        tontine=tontine,
        membre=membre,
        est_payee=False
    ).count()

    est_en_regle = (cotisations_manquantes == 0 and sanctions_non_payees == 0)

    return {
        'est_en_regle': est_en_regle,
        'cotisations_payees': cotisations_payees,
        'cotisations_manquantes': cotisations_manquantes,
        'montant_total_cotise': montant_total,
        'montant_du': montant_du,
        'sanctions_non_payees': sanctions_non_payees,
    }


def calculer_montant_cotisation_periode(tontine, membre, mois, annee):

    souscriptions = Souscription.objects.filter(
        tontine=tontine,
        membre=membre,
        est_actif=True
    )

    total_parts = sum(s.nombre_parts for s in souscriptions)
    montant_total = total_parts * tontine.montant_cotisation

    return montant_total