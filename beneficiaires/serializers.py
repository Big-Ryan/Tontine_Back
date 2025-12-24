from rest_framework import serializers
from django.contrib.auth import get_user_model
from decimal import Decimal
from datetime import date
from dateutil.relativedelta import relativedelta
from .models import Beneficiaire
from tontines.models import Tontine
from souscriptions.models import Souscription

User = get_user_model()


class MembreSimpleSerializer(serializers.ModelSerializer):

    nom_complet = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'nom_complet', 'first_name', 'last_name']
        read_only_fields = fields


class TontineSimpleSerializer(serializers.ModelSerializer):

    class Meta:
        model = Tontine
        fields = ['id', 'denomination', 'montant_cotisation', 'periodicite']
        read_only_fields = fields


class BeneficiaireListSerializer(serializers.ModelSerializer):

    membre = MembreSimpleSerializer(read_only=True)
    tontine = TontineSimpleSerializer(read_only=True)
    attribue_par = MembreSimpleSerializer(read_only=True)

    class Meta:
        model = Beneficiaire
        fields = [
            'id',
            'tontine',
            'membre',
            'mois',
            'annee',
            'ordre',
            'montant_recu',
            'date_reception',
            'est_paye',
            'date_paiement_effectif',
            'attribue_par',
            'created_at',
        ]
        read_only_fields = fields


class BeneficiaireDetailSerializer(serializers.ModelSerializer):

    membre = MembreSimpleSerializer(read_only=True)
    tontine = TontineSimpleSerializer(read_only=True)
    attribue_par = MembreSimpleSerializer(read_only=True)
    montant_attendu = serializers.SerializerMethodField()
    parts_membre = serializers.SerializerMethodField()

    class Meta:
        model = Beneficiaire
        fields = [
            'id',
            'tontine',
            'membre',
            'mois',
            'annee',
            'ordre',
            'montant_recu',
            'montant_attendu',
            'parts_membre',
            'date_reception',
            'est_paye',
            'date_paiement_effectif',
            'attribue_par',
            'commentaire',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'created_at',
            'updated_at',
            'attribue_par',
            'montant_attendu',
            'parts_membre',
        ]

    def get_montant_attendu(self, obj):

        return obj._calculate_expected_amount()

    def get_parts_membre(self, obj):

        souscriptions = Souscription.objects.filter(
            tontine=obj.tontine,
            membre=obj.membre,
            est_actif=True
        )
        return sum(s.nombre_parts for s in souscriptions)


class BeneficiaireCreateSerializer(serializers.ModelSerializer):

    montant_attendu = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
        help_text="Montant calculé automatiquement"
    )

    class Meta:
        model = Beneficiaire
        fields = [
            'tontine',
            'membre',
            'mois',
            'annee',
            'ordre',
            'montant_recu',
            'montant_attendu',
            'date_reception',
            'est_paye',
            'commentaire',
        ]

    def _get_premiere_periode_date(self, tontine):

        return self._get_next_periode_date(tontine.date_debut, tontine.periodicite)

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

    def _get_expected_periode_date(self, tontine, numero_periode):

        current_date = self._get_premiere_periode_date(tontine)

        for i in range(numero_periode - 1):
            current_date = self._get_next_periode_date(current_date, tontine.periodicite)

        return current_date

    def _get_numero_periode_from_date(self, tontine, mois, annee):

        premiere_periode = self._get_premiere_periode_date(tontine)
        date_benefice = date(annee, mois, 1)

        if tontine.periodicite == 'QUOTIDIENNE':
            delta_days = (date_benefice - premiere_periode).days
            return delta_days + 1

        elif tontine.periodicite == 'HEBDOMADAIRE':
            delta_days = (date_benefice - premiere_periode).days
            return (delta_days // 7) + 1

        elif tontine.periodicite == 'BIMENSUELLE':
            delta_days = (date_benefice - premiere_periode).days
            return (delta_days // 14) + 1

        elif tontine.periodicite == 'MENSUELLE':
            delta_months = (date_benefice.year - premiere_periode.year) * 12 + (
                        date_benefice.month - premiere_periode.month)
            return delta_months + 1

        elif tontine.periodicite == 'BIMESTRIELLE':
            delta_months = (date_benefice.year - premiere_periode.year) * 12 + (
                        date_benefice.month - premiere_periode.month)
            return (delta_months // 2) + 1

        elif tontine.periodicite == 'TRIMESTRIELLE':
            delta_months = (date_benefice.year - premiere_periode.year) * 12 + (
                        date_benefice.month - premiere_periode.month)
            return (delta_months // 3) + 1

        elif tontine.periodicite == 'SEMESTRIELLE':
            delta_months = (date_benefice.year - premiere_periode.year) * 12 + (
                        date_benefice.month - premiere_periode.month)
            return (delta_months // 6) + 1

        elif tontine.periodicite == 'ANNUELLE':
            delta_years = date_benefice.year - premiere_periode.year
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
                "Seuls les membres peuvent être bénéficiaires."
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
        mois = data.get('mois')
        annee = data.get('annee')
        ordre = data.get('ordre', 1)
        montant_recu = data.get('montant_recu')
        date_reception = data.get('date_reception')

        if tontine and date_reception and mois and annee:

            jour_debut = tontine.date_debut.day

            try:
                date_attendue = date(annee, mois, jour_debut)
            except ValueError:

                if mois == 2:

                    if annee % 4 == 0 and (annee % 100 != 0 or annee % 400 == 0):
                        date_attendue = date(annee, mois, 29)
                    else:
                        date_attendue = date(annee, mois, 28)
                elif mois in [4, 6, 9, 11]:

                    date_attendue = date(annee, mois, 30)
                else:
                    date_attendue = date(annee, mois, 31)

            if date_reception != date_attendue:
                raise serializers.ValidationError({
                    'date_reception': f'La date de réception ({date_reception.strftime("%d/%m/%Y")}) doit correspondre '
                                      f'exactement à la période {mois:02d}/{annee} avec le même jour que le début de la tontine. '
                                      f'Date attendue : {date_attendue.strftime("%d/%m/%Y")}.'
                })

            premiere_periode = self._get_premiere_periode_date(tontine)
            if date_reception < premiere_periode:
                raise serializers.ValidationError({
                    'date_reception': f'La date de réception ({date_reception.strftime("%d/%m/%Y")}) ne peut pas être avant la première période. '
                                      f'La tontine débute le {tontine.date_debut.strftime("%d/%m/%Y")}, '
                                      f'le premier bénéficiaire bouffe à partir du {premiere_periode.strftime("%d/%m/%Y")}.'
                })

            if date_reception > tontine.date_fin:
                raise serializers.ValidationError({
                    'date_reception': f'La date de réception ({date_reception.strftime("%d/%m/%Y")}) ne peut pas être postérieure à la fin de la tontine ({tontine.date_fin.strftime("%d/%m/%Y")}).'
                })

        if tontine and membre:
            if not tontine.membres.filter(id=membre.id).exists():
                raise serializers.ValidationError({
                    'membre': 'Ce membre ne fait pas partie de la tontine.'
                })

        if tontine and montant_recu:
            souscriptions = Souscription.objects.filter(
                tontine=tontine,
                est_actif=True
            )

            total_parts = sum(s.nombre_parts for s in souscriptions)
            montant_attendu = total_parts * tontine.montant_cotisation

            data['_montant_attendu'] = montant_attendu

            tolerance = Decimal('1.00')
            if abs(montant_recu - montant_attendu) > tolerance:
                raise serializers.ValidationError({
                    'montant_recu': f'Le montant reçu ({montant_recu} FCFA) ne correspond pas '
                                    f'au montant attendu ({montant_attendu} FCFA). '
                                    f'Le montant doit être égal au nombre total de parts ({total_parts}) '
                                    f'× montant de cotisation ({tontine.montant_cotisation} FCFA).'
                })

        if tontine and membre:
            souscriptions_membre = Souscription.objects.filter(
                tontine=tontine,
                membre=membre,
                est_actif=True
            )

            total_parts_membre = sum(s.nombre_parts for s in souscriptions_membre)

            if total_parts_membre == 0:
                raise serializers.ValidationError({
                    'membre': 'Ce membre n\'a aucune part active dans cette tontine.'
                })

            benefices_existants = Beneficiaire.objects.filter(
                tontine=tontine,
                membre=membre
            ).count()

            if benefices_existants >= total_parts_membre:
                raise serializers.ValidationError({
                    'membre': f'Ce membre a déjà bénéficié {benefices_existants} fois. '
                              f'Il ne peut bénéficier que {total_parts_membre} fois '
                              f'(nombre de parts souscrites : {total_parts_membre}).'
                })

        if tontine and mois and annee:
            date_benefice = date(annee, mois, 1)
            premiere_periode = self._get_premiere_periode_date(tontine)
            date_premiere_periode_mois = date(premiere_periode.year, premiere_periode.month, 1)
            date_fin_mois = date(tontine.date_fin.year, tontine.date_fin.month, 1)

            if date_benefice < date_premiere_periode_mois:
                raise serializers.ValidationError({
                    'mois': f'La date du bénéfice ({mois}/{annee}) est avant la première période. '
                            f'La tontine débute le {tontine.date_debut.strftime("%d/%m/%Y")}, '
                            f'la première période de bénéfice est le {premiere_periode.strftime("%d/%m/%Y")}.'
                })

            if date_benefice > date_fin_mois:
                raise serializers.ValidationError({
                    'annee': f'La date du bénéfice ({mois}/{annee}) est postérieure à la fin de la tontine ({tontine.date_fin.strftime("%d/%m/%Y")}).'
                })

            beneficiaire_existe = Beneficiaire.objects.filter(
                tontine=tontine,
                mois=mois,
                annee=annee
            ).exists()

            if beneficiaire_existe:
                raise serializers.ValidationError({
                    'mois': f'Un bénéficiaire a déjà été attribué pour la période {mois}/{annee}. '
                            f'Une seule personne peut bénéficier par période selon la périodicité {tontine.get_periodicite_display()}.'
                })

            numero_periode_actuelle = self._get_numero_periode_from_date(tontine, mois, annee)

            if numero_periode_actuelle > 1:

                date_periode_precedente = self._get_expected_periode_date(tontine, numero_periode_actuelle - 1)
                mois_prec = date_periode_precedente.month
                annee_prec = date_periode_precedente.year

                beneficiaire_precedent = Beneficiaire.objects.filter(
                    tontine=tontine,
                    mois=mois_prec,
                    annee=annee_prec
                ).exists()

                if not beneficiaire_precedent:
                    periodicite_display = tontine.get_periodicite_display().lower()
                    raise serializers.ValidationError({
                        'mois': f'Vous devez d\'abord attribuer un bénéficiaire pour la période précédente ({mois_prec:02d}/{annee_prec}). '
                                f'La tontine est {periodicite_display}, chaque période doit avoir un bénéficiaire dans l\'ordre.'
                    })

            date_attendue = self._get_expected_periode_date(tontine, numero_periode_actuelle)

            if date_benefice.month != date_attendue.month or date_benefice.year != date_attendue.year:
                periodicite_display = tontine.get_periodicite_display().lower()
                raise serializers.ValidationError({
                    'mois': f'Pour une périodicité {periodicite_display}, la période {numero_periode_actuelle} '
                            f'doit être en {date_attendue.month:02d}/{date_attendue.year}, pas en {mois:02d}/{annee}.'
                })

        if ordre != 1:
            raise serializers.ValidationError({
                'ordre': 'L\'ordre doit être 1 car il n\'y a qu\'un seul bénéficiaire par période.'
            })

        return data

    def create(self, validated_data):

        validated_data.pop('_montant_attendu', None)

        validated_data['ordre'] = 1

        request = self.context.get('request')
        validated_data['attribue_par'] = request.user if request else None
        return super().create(validated_data)

    def to_representation(self, instance):

        data = super().to_representation(instance)

        souscriptions = Souscription.objects.filter(
            tontine=instance.tontine,
            est_actif=True
        )
        total_parts = sum(s.nombre_parts for s in souscriptions)
        montant_attendu = total_parts * instance.tontine.montant_cotisation

        data['montant_attendu'] = str(montant_attendu)

        return data


class BeneficiaireStatsSerializer(serializers.Serializer):

    total_beneficiaires = serializers.IntegerField()
    beneficiaires_payes = serializers.IntegerField()
    beneficiaires_non_payes = serializers.IntegerField()
    montant_total_distribue = serializers.DecimalField(max_digits=12, decimal_places=2)
    montant_paye = serializers.DecimalField(max_digits=12, decimal_places=2)
    montant_non_paye = serializers.DecimalField(max_digits=12, decimal_places=2)


class BeneficiaireUpdateSerializer(serializers.ModelSerializer):

    montant_attendu = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
        help_text="Montant calculé automatiquement"
    )

    class Meta:
        model = Beneficiaire
        fields = [
            'membre',
            'mois',
            'annee',
            'montant_recu',
            'montant_attendu',
            'date_reception',
            'est_paye',
            'date_paiement_effectif',
            'commentaire',
        ]
        read_only_fields = ['tontine', 'ordre']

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

    def validate_membre(self, value):

        if value.role != 'MEMBER':
            raise serializers.ValidationError(
                "Seuls les membres peuvent être bénéficiaires."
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

        instance = self.instance

        tontine = instance.tontine
        membre = data.get('membre', instance.membre)
        mois = data.get('mois', instance.mois)
        annee = data.get('annee', instance.annee)
        montant_recu = data.get('montant_recu', instance.montant_recu)
        date_reception = data.get('date_reception', instance.date_reception)

        if date_reception and mois and annee:
            jour_debut = tontine.date_debut.day

            try:
                date_attendue = date(annee, mois, jour_debut)
            except ValueError:

                if mois == 2:
                    if annee % 4 == 0 and (annee % 100 != 0 or annee % 400 == 0):
                        date_attendue = date(annee, mois, 29)
                    else:
                        date_attendue = date(annee, mois, 28)
                elif mois in [4, 6, 9, 11]:
                    date_attendue = date(annee, mois, 30)
                else:
                    date_attendue = date(annee, mois, 31)

            if date_reception != date_attendue:
                raise serializers.ValidationError({
                    'date_reception': f'La date de réception ({date_reception.strftime("%d/%m/%Y")}) doit correspondre '
                                      f'exactement à la période {mois:02d}/{annee} avec le même jour que le début de la tontine. '
                                      f'Date attendue : {date_attendue.strftime("%d/%m/%Y")}.'
                })

            premiere_periode = self._get_premiere_periode_date(tontine)
            if date_reception < premiere_periode:
                raise serializers.ValidationError({
                    'date_reception': f'La date de réception ne peut pas être avant la première période ({premiere_periode.strftime("%d/%m/%Y")}).'
                })

            if date_reception > tontine.date_fin:
                raise serializers.ValidationError({
                    'date_reception': f'La date de réception ne peut pas dépasser la fin de la tontine ({tontine.date_fin.strftime("%d/%m/%Y")}).'
                })

        if membre:
            if not tontine.membres.filter(id=membre.id).exists():
                raise serializers.ValidationError({
                    'membre': 'Ce membre ne fait pas partie de la tontine.'
                })

        if montant_recu:
            from souscriptions.models import Souscription
            souscriptions = Souscription.objects.filter(
                tontine=tontine,
                est_actif=True
            )

            total_parts = sum(s.nombre_parts for s in souscriptions)
            montant_attendu = total_parts * tontine.montant_cotisation

            tolerance = Decimal('1.00')
            if abs(montant_recu - montant_attendu) > tolerance:
                raise serializers.ValidationError({
                    'montant_recu': f'Le montant reçu ({montant_recu} FCFA) ne correspond pas '
                                    f'au montant attendu ({montant_attendu} FCFA).'
                })

        if membre:
            from souscriptions.models import Souscription
            souscriptions_membre = Souscription.objects.filter(
                tontine=tontine,
                membre=membre,
                est_actif=True
            )

            total_parts_membre = sum(s.nombre_parts for s in souscriptions_membre)

            if total_parts_membre == 0:
                raise serializers.ValidationError({
                    'membre': 'Ce membre n\'a aucune part active dans cette tontine.'
                })

            benefices_existants = Beneficiaire.objects.filter(
                tontine=tontine,
                membre=membre
            ).exclude(pk=instance.pk).count()

            if benefices_existants >= total_parts_membre:
                raise serializers.ValidationError({
                    'membre': f'Ce membre a déjà bénéficié {benefices_existants} fois. '
                              f'Il ne peut bénéficier que {total_parts_membre} fois '
                              f'(nombre de parts souscrites : {total_parts_membre}).'
                })

        if mois and annee:
            beneficiaire_existe = Beneficiaire.objects.filter(
                tontine=tontine,
                mois=mois,
                annee=annee
            ).exclude(pk=instance.pk).exists()

            if beneficiaire_existe:
                raise serializers.ValidationError({
                    'mois': f'Un bénéficiaire a déjà été attribué pour la période {mois}/{annee}.'
                })

        if mois and annee:
            date_benefice = date(annee, mois, 1)
            premiere_periode = self._get_premiere_periode_date(tontine)
            date_premiere_periode_mois = date(premiere_periode.year, premiere_periode.month, 1)
            date_fin_mois = date(tontine.date_fin.year, tontine.date_fin.month, 1)

            if date_benefice < date_premiere_periode_mois:
                raise serializers.ValidationError({
                    'mois': f'La période {mois}/{annee} est avant la première période de bénéfice.'
                })

            if date_benefice > date_fin_mois:
                raise serializers.ValidationError({
                    'annee': f'La période {mois}/{annee} dépasse la fin de la tontine.'
                })

        return data

    def to_representation(self, instance):

        data = super().to_representation(instance)

        from souscriptions.models import Souscription
        souscriptions = Souscription.objects.filter(
            tontine=instance.tontine,
            est_actif=True
        )
        total_parts = sum(s.nombre_parts for s in souscriptions)
        montant_attendu = total_parts * instance.tontine.montant_cotisation

        data['montant_attendu'] = str(montant_attendu)

        return data