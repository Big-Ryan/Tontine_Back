from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import date
from dateutil.relativedelta import relativedelta
from .models import Cotisation, CotisationManquante
from beneficiaires.models import Beneficiaire
from sanctions.models import Sanction

User = get_user_model()


class MembreSimpleSerializer(serializers.ModelSerializer):
    nom_complet = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'nom_complet']
        read_only_fields = fields


class CotisationListSerializer(serializers.ModelSerializer):

    membre_name = serializers.CharField(source='membre.get_full_name', read_only=True)
    tontine_name = serializers.CharField(source='tontine.denomination', read_only=True)
    association_name = serializers.CharField(source='tontine.association.denomination', read_only=True)
    souscription_name = serializers.CharField(source='souscription.nom_souscription', read_only=True)
    periode = serializers.CharField(source='get_periode_display', read_only=True)
    jours_retard = serializers.IntegerField(source='jours_de_retard', read_only=True)

    class Meta:
        model = Cotisation
        fields = [
            'id',
            'tontine',
            'tontine_name',
            'association_name',
            'membre',
            'membre_name',
            'souscription',
            'souscription_name',
            'mois',
            'annee',
            'periode',
            'numero_periode',
            'date_cotisation',
            'date_limite',
            'montant',
            'est_en_retard',
            'est_payee',
            'jours_retard',
            'created_at',
        ]


class CotisationDetailSerializer(serializers.ModelSerializer):

    membre_detail = MembreSimpleSerializer(source='membre', read_only=True)
    tontine_detail = serializers.SerializerMethodField()
    souscription_detail = serializers.SerializerMethodField()
    enregistree_par_name = serializers.CharField(source='enregistree_par.get_full_name', read_only=True)
    periode = serializers.CharField(source='get_periode_display', read_only=True)
    jours_retard = serializers.IntegerField(source='jours_de_retard', read_only=True)
    sanction_info = serializers.SerializerMethodField()

    class Meta:
        model = Cotisation
        fields = [
            'id',
            'tontine',
            'tontine_detail',
            'membre',
            'membre_detail',
            'souscription',
            'souscription_detail',
            'mois',
            'annee',
            'periode',
            'numero_periode',
            'date_cotisation',
            'date_limite',
            'date_paiement_effectif',
            'montant',
            'est_en_retard',
            'est_payee',
            'jours_retard',
            'sanction_appliquee',
            'sanction_info',
            'enregistree_par',
            'enregistree_par_name',
            'commentaire',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_tontine_detail(self, obj):
        return {
            'id': obj.tontine.id,
            'denomination': obj.tontine.denomination,
            'montant_cotisation': obj.tontine.montant_cotisation,
            'periodicite': obj.tontine.get_periodicite_display(),
        }

    def get_souscription_detail(self, obj):
        return {
            'id': obj.souscription.id,
            'nom_souscription': obj.souscription.nom_souscription,
            'nombre_parts': obj.souscription.nombre_parts,
        }

    def get_sanction_info(self, obj):
        if obj.sanction_appliquee:
            return {
                'id': obj.sanction_appliquee.id,
                'type': obj.sanction_appliquee.get_type_sanction_display(),
                'montant': obj.sanction_appliquee.montant_sanction,
                'est_payee': obj.sanction_appliquee.est_payee,
            }
        return None


class CotisationCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Cotisation
        fields = [
            'tontine',
            'membre',
            'souscription',
            'mois',
            'annee',
            'commentaire',
        ]

    def _get_premiere_periode_date(self, tontine):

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

    def _get_date_limite(self, tontine, mois, annee):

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

    def _get_numero_periode(self, tontine, mois, annee):

        premiere_periode = self._get_premiere_periode_date(tontine)
        date_periode = date(annee, mois, 1)

        if tontine.periodicite == 'MENSUELLE':
            delta_months = (date_periode.year - premiere_periode.year) * 12 + (
                    date_periode.month - premiere_periode.month)
            return delta_months + 1
        elif tontine.periodicite == 'BIMESTRIELLE':
            delta_months = (date_periode.year - premiere_periode.year) * 12 + (
                    date_periode.month - premiere_periode.month)
            return (delta_months // 2) + 1
        elif tontine.periodicite == 'TRIMESTRIELLE':
            delta_months = (date_periode.year - premiere_periode.year) * 12 + (
                    date_periode.month - premiere_periode.month)
            return (delta_months // 3) + 1
        elif tontine.periodicite == 'SEMESTRIELLE':
            delta_months = (date_periode.year - premiere_periode.year) * 12 + (
                    date_periode.month - premiere_periode.month)
            return (delta_months // 6) + 1
        elif tontine.periodicite == 'ANNUELLE':
            delta_years = date_periode.year - premiere_periode.year
            return delta_years + 1

        return 1

    def validate_tontine(self, value):
        if not value.est_active:
            raise serializers.ValidationError(
                "Cette tontine n'est pas active."
            )
        if value.est_bloquee:
            raise serializers.ValidationError(
                "Cette tontine est bloquée."
            )
        return value

    def validate_membre(self, value):
        if value.role != 'MEMBER':
            raise serializers.ValidationError(
                "Seuls les membres peuvent cotiser."
            )
        return value

    def validate_mois(self, value):
        if value < 1 or value > 12:
            raise serializers.ValidationError(
                'Le mois doit être entre 1 et 12.'
            )
        return value

    def validate_annee(self, value):
        if value < 2020:
            raise serializers.ValidationError(
                'L\'année doit être supérieure ou égale à 2020.'
            )
        return value

    def validate(self, data):
        tontine = data.get('tontine')
        membre = data.get('membre')
        souscription = data.get('souscription')
        mois = data.get('mois')
        annee = data.get('annee')

        date_cotisation = timezone.now().date()
        data['date_cotisation'] = date_cotisation
        data['date_paiement_effectif'] = date_cotisation

        if tontine and date_cotisation:
            if date_cotisation < tontine.date_debut:
                raise serializers.ValidationError({
                    'date_cotisation': f'La date de cotisation ({date_cotisation.strftime("%d/%m/%Y")}) '
                                       f'ne peut pas être avant le début de la tontine ({tontine.date_debut.strftime("%d/%m/%Y")}).'
                })

            if date_cotisation > tontine.date_fin:
                raise serializers.ValidationError({
                    'date_cotisation': f'La date de cotisation ({date_cotisation.strftime("%d/%m/%Y")}) '
                                       f'ne peut pas être après la fin de la tontine ({tontine.date_fin.strftime("%d/%m/%Y")}).'
                })

        if tontine and membre:
            if not tontine.membres.filter(id=membre.id).exists():
                raise serializers.ValidationError({
                    'membre': 'Ce membre ne fait pas partie de la tontine.'
                })

        if souscription:
            if souscription.membre != membre:
                raise serializers.ValidationError({
                    'souscription': 'Cette souscription n\'appartient pas à ce membre.'
                })
            if souscription.tontine != tontine:
                raise serializers.ValidationError({
                    'souscription': 'Cette souscription n\'appartient pas à cette tontine.'
                })
            if not souscription.est_actif:
                raise serializers.ValidationError({
                    'souscription': 'Cette souscription n\'est pas active.'
                })

        if Cotisation.objects.filter(
                tontine=tontine,
                souscription=souscription,
                mois=mois,
                annee=annee
        ).exists():
            raise serializers.ValidationError({
                'mois': f'Une cotisation existe déjà pour cette souscription "{souscription.nom_souscription}" '
                        f'pour la période {mois:02d}/{annee}.'
            })

        if tontine and mois and annee:
            date_limite = self._get_date_limite(tontine, mois, annee)
            numero_periode = self._get_numero_periode(tontine, mois, annee)

            data['date_limite'] = date_limite
            data['numero_periode'] = numero_periode

            premiere_periode = self._get_premiere_periode_date(tontine)
            if date_limite < premiere_periode:
                raise serializers.ValidationError({
                    'mois': f'La période {mois:02d}/{annee} est avant le début de la tontine.'
                })

            if date_limite > tontine.date_fin:
                raise serializers.ValidationError({
                    'annee': f'La période {mois:02d}/{annee} est après la fin de la tontine.'
                })

        if souscription and tontine:
            montant = souscription.nombre_parts * tontine.montant_cotisation
            data['montant'] = montant

        date_paiement = data.get('date_paiement_effectif', date_cotisation)
        if date_paiement and data.get('date_limite'):
            data['est_en_retard'] = date_paiement > data['date_limite']

        if tontine and membre and mois and annee:
            beneficiaire = Beneficiaire.objects.filter(
                tontine=tontine,
                membre=membre,
                mois=mois,
                annee=annee
            ).first()

            if beneficiaire:
                data['_doit_beneficier'] = True
            else:
                data['_doit_beneficier'] = False

        return data

    def create(self, validated_data):
        request = self.context.get('request')
        doit_beneficier = validated_data.pop('_doit_beneficier', False)

        membre = validated_data['membre']
        tontine = validated_data['tontine']

        if request and request.user != membre:

            association = tontine.association
            is_authorized = (
                    association.created_by == request.user or
                    (hasattr(association, 'gestionnaire') and association.gestionnaire == request.user) or
                    tontine.created_by == request.user or
                    request.user.is_super_admin
            )

            if not is_authorized:
                raise serializers.ValidationError(
                    "Vous n'êtes pas autorisé à enregistrer cette cotisation."
                )

        validated_data['enregistree_par'] = request.user if request else None
        validated_data['est_payee'] = True

        cotisation = super().create(validated_data)

        if cotisation.est_en_retard:
            self._appliquer_sanction(cotisation, doit_beneficier)

        CotisationManquante.objects.filter(
            tontine=cotisation.tontine,
            membre=cotisation.membre,
            souscription=cotisation.souscription,
            mois=cotisation.mois,
            annee=cotisation.annee,
            est_reglee=False
        ).update(
            est_reglee=True,
            date_reglement=cotisation.date_cotisation
        )

        return cotisation

    def _appliquer_sanction(self, cotisation, doit_beneficier):

        tontine = cotisation.tontine

        if doit_beneficier:

            montant_sanction = tontine.sanction_beneficiee or (tontine.sanction_non_beneficiee * 2)
            type_sanction = 'RETARD_BENEFICIAIRE'
            motif = f"Cotisation en retard pour la période {cotisation.get_periode_display()} - Période de bénéfice"
        else:

            montant_sanction = tontine.sanction_non_beneficiee
            type_sanction = 'RETARD_NON_BENEFICIAIRE'
            motif = f"Cotisation en retard pour la période {cotisation.get_periode_display()}"

        if montant_sanction and montant_sanction > 0:
            sanction = Sanction.objects.create(
                tontine=tontine,
                membre=cotisation.membre,
                type_sanction=type_sanction,
                motif=motif,
                montant_sanction=montant_sanction,
                date_sanction=timezone.now(),
                attribuee_par=cotisation.enregistree_par
            )

            cotisation.sanction_appliquee = sanction
            cotisation.save(update_fields=['sanction_appliquee'])


class CotisationUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Cotisation
        fields = [
            'date_cotisation',
            'date_paiement_effectif',
            'est_payee',
            'commentaire',
        ]

    def validate(self, data):
        instance = self.instance
        request = self.context.get('request')

        if 'date_cotisation' in data or 'date_paiement_effectif' in data:
            if not instance.peut_etre_modifiee_par(request.user):
                raise serializers.ValidationError(
                    "Seuls les gestionnaires peuvent modifier les dates de cotisation."
                )

        if request and not instance.peut_etre_modifiee_par(request.user):
            raise serializers.ValidationError(
                "Vous n'êtes pas autorisé à modifier cette cotisation."
            )

        date_cotisation = data.get('date_cotisation', instance.date_cotisation)
        tontine = instance.tontine

        if date_cotisation:
            if date_cotisation < tontine.date_debut:
                raise serializers.ValidationError({
                    'date_cotisation': f'La date de cotisation ({date_cotisation.strftime("%d/%m/%Y")}) '
                                       f'ne peut pas être avant le début de la tontine ({tontine.date_debut.strftime("%d/%m/%Y")}).'
                })

            if date_cotisation > tontine.date_fin:
                raise serializers.ValidationError({
                    'date_cotisation': f'La date de cotisation ({date_cotisation.strftime("%d/%m/%Y")}) '
                                       f'ne peut pas être après la fin de la tontine ({tontine.date_fin.strftime("%d/%m/%Y")}).'
                })

        return data


class CotisationStatsSerializer(serializers.Serializer):

    total_cotisations = serializers.IntegerField()
    cotisations_en_regle = serializers.IntegerField()
    cotisations_en_retard = serializers.IntegerField()
    cotisations_non_payees = serializers.IntegerField()
    montant_total_cotise = serializers.DecimalField(max_digits=12, decimal_places=2)
    montant_en_retard = serializers.DecimalField(max_digits=12, decimal_places=2)
    taux_paiement = serializers.DecimalField(max_digits=5, decimal_places=2)


class CotisationManquanteSerializer(serializers.ModelSerializer):

    membre_name = serializers.CharField(source='membre.get_full_name', read_only=True)
    tontine_name = serializers.CharField(source='tontine.denomination', read_only=True)
    souscription_name = serializers.CharField(source='souscription.nom_souscription', read_only=True)
    periode = serializers.SerializerMethodField()
    sanction_info = serializers.SerializerMethodField()

    class Meta:
        model = CotisationManquante
        fields = [
            'id',
            'tontine',
            'tontine_name',
            'membre',
            'membre_name',
            'souscription',
            'souscription_name',
            'mois',
            'annee',
            'periode',
            'numero_periode',
            'montant_du',
            'date_limite_depassee',
            'sanction_generee',
            'sanction_info',
            'est_reglee',
            'date_reglement',
            'created_at',
        ]

    def get_periode(self, obj):
        return f"{obj.mois:02d}/{obj.annee}"

    def get_sanction_info(self, obj):
        if obj.sanction_generee:
            return {
                'id': obj.sanction_generee.id,
                'montant': obj.sanction_generee.montant_sanction,
                'est_payee': obj.sanction_generee.est_payee,
            }
        return None