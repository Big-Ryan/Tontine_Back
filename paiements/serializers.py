from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Paiement

User = get_user_model()


class PaiementListSerializer(serializers.ModelSerializer):

    membre_name = serializers.CharField(source='membre.get_full_name', read_only=True)
    association_name = serializers.CharField(source='association.denomination', read_only=True)
    type_paiement_display = serializers.CharField(source='get_type_paiement_display', read_only=True)
    valide_par_name = serializers.SerializerMethodField()
    coherence_montant = serializers.SerializerMethodField()

    class Meta:
        model = Paiement
        fields = [
            'id',
            'reference',
            'membre',
            'membre_name',
            'association',
            'association_name',
            'type_paiement',
            'type_paiement_display',
            'montant',
            'mode_paiement',
            'date_paiement',
            'est_valide',
            'date_validation',
            'valide_par_name',
            'coherence_montant',
            'created_at',
        ]

    def get_valide_par_name(self, obj):
        if obj.valide_par:
            return obj.valide_par.get_full_name()
        return None

    def get_coherence_montant(self, obj):

        return obj.verifier_coherence_montant()


class PaiementDetailSerializer(serializers.ModelSerializer):

    membre_detail = serializers.SerializerMethodField()
    association_detail = serializers.SerializerMethodField()
    type_paiement_display = serializers.CharField(source='get_type_paiement_display', read_only=True)
    valide_par_detail = serializers.SerializerMethodField()
    enregistre_par_name = serializers.CharField(source='enregistre_par.get_full_name', read_only=True)

    montant_cotisations = serializers.DecimalField(
        source='get_montant_cotisations',
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    montant_sanctions = serializers.DecimalField(
        source='get_montant_sanctions',
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    montant_epargnes = serializers.DecimalField(
        source='get_montant_epargnes',
        max_digits=12,
        decimal_places=2,
        read_only=True
    )
    montant_assurances = serializers.DecimalField(
        source='get_montant_assurances',
        max_digits=12,
        decimal_places=2,
        read_only=True
    )

    cotisation_ids = serializers.PrimaryKeyRelatedField(
        source='cotisations',
        many=True,
        read_only=True
    )
    sanction_ids = serializers.PrimaryKeyRelatedField(
        source='sanctions',
        many=True,
        read_only=True
    )
    epargne_ids = serializers.PrimaryKeyRelatedField(
        source='epargnes',
        many=True,
        read_only=True
    )
    assurance_ids = serializers.PrimaryKeyRelatedField(
        source='assurances',
        many=True,
        read_only=True
    )

    coherence_montant = serializers.SerializerMethodField()

    class Meta:
        model = Paiement
        fields = [
            'id',
            'reference',
            'membre',
            'membre_detail',
            'association',
            'association_detail',
            'type_paiement',
            'type_paiement_display',
            'montant',
            'mode_paiement',
            'date_paiement',
            'lieu',
            'est_valide',
            'date_validation',
            'valide_par',
            'valide_par_detail',
            'enregistre_par',
            'enregistre_par_name',
            'commentaire',
            'montant_cotisations',
            'montant_sanctions',
            'montant_epargnes',
            'montant_assurances',
            'cotisation_ids',
            'sanction_ids',
            'epargne_ids',
            'assurance_ids',
            'coherence_montant',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'reference', 'created_at', 'updated_at']

    def get_membre_detail(self, obj):
        return {
            'id': obj.membre.id,
            'nom_complet': obj.membre.get_full_name(),
            'email': obj.membre.email,
            'phone': obj.membre.phone,
        }

    def get_association_detail(self, obj):
        return {
            'id': obj.association.id,
            'denomination': obj.association.denomination,
            'compte_om': obj.association.compte_om,
            'compte_momo': obj.association.compte_momo,
            'compte_bancaire': obj.association.compte_bancaire,
        }

    def get_valide_par_detail(self, obj):
        if obj.valide_par:
            return {
                'id': obj.valide_par.id,
                'nom_complet': obj.valide_par.get_full_name(),
                'email': obj.valide_par.email,
            }
        return None

    def get_coherence_montant(self, obj):
        return obj.verifier_coherence_montant()


class PaiementCreateSerializer(serializers.ModelSerializer):

    cotisation_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        write_only=True
    )
    sanction_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        write_only=True
    )
    epargne_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        write_only=True
    )
    assurance_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        write_only=True
    )

    class Meta:
        model = Paiement
        fields = [
            'association',
            'type_paiement',
            'montant',
            'mode_paiement',
            'date_paiement',
            'lieu',
            'commentaire',
            'cotisation_ids',
            'sanction_ids',
            'epargne_ids',
            'assurance_ids',
        ]

    def validate_association(self, value):

        if not value.is_active:
            raise serializers.ValidationError("Cette association n'est pas active.")
        return value

    def validate_montant(self, value):

        if value <= 0:
            raise serializers.ValidationError("Le montant doit être supérieur à 0.")
        return value

    def validate_mode_paiement(self, value):

        if not value or value.strip() == '':
            raise serializers.ValidationError("Le mode de paiement est obligatoire.")
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        association = attrs.get('association')

        if not association.membres.filter(id=request.user.id).exists():
            raise serializers.ValidationError({
                'association': "Vous devez être membre de cette association pour effectuer un paiement."
            })

        mode_paiement = attrs.get('mode_paiement', '').upper()
        modes_valides = []

        if association.compte_om:
            modes_valides.append('OM')
            modes_valides.append('ORANGE MONEY')
        if association.compte_momo:
            modes_valides.append('MOMO')
            modes_valides.append('MTN MOBILE MONEY')
        if association.compte_bancaire:
            modes_valides.append('BANCAIRE')
            modes_valides.append('VIREMENT')

        if not any(mode in mode_paiement for mode in modes_valides):
            raise serializers.ValidationError({
                'mode_paiement': f"Mode de paiement invalide. Modes disponibles: {', '.join(modes_valides)}"
            })

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')

        cotisation_ids = validated_data.pop('cotisation_ids', [])
        sanction_ids = validated_data.pop('sanction_ids', [])
        epargne_ids = validated_data.pop('epargne_ids', [])
        assurance_ids = validated_data.pop('assurance_ids', [])

        validated_data['membre'] = request.user
        validated_data['enregistre_par'] = request.user

        paiement = Paiement.objects.create(**validated_data)

        if cotisation_ids:
            from cotisations.models import Cotisation
            cotisations = Cotisation.objects.filter(id__in=cotisation_ids, membre=request.user)
            paiement.cotisations.set(cotisations)

        if sanction_ids:
            from sanctions.models import Sanction
            sanctions = Sanction.objects.filter(id__in=sanction_ids, membre=request.user)
            paiement.sanctions.set(sanctions)

        if epargne_ids:
            from epargnes.models import Epargne
            epargnes = Epargne.objects.filter(id__in=epargne_ids, membre=request.user)
            paiement.epargnes.set(epargnes)

        if assurance_ids:
            from assurances.models import Assurance
            assurances = Assurance.objects.filter(id__in=assurance_ids, membre=request.user)
            paiement.assurances.set(assurances)

        return paiement


class PaiementValidationSerializer(serializers.Serializer):

    valider = serializers.BooleanField(
        help_text="True pour valider, False pour annuler la validation"
    )

    commentaire = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Commentaire sur la validation"
    )

    def validate(self, attrs):
        request = self.context.get('request')
        paiement = self.context.get('paiement')

        if not paiement.peut_etre_valide_par(request.user):
            raise serializers.ValidationError(
                "Vous n'avez pas les droits pour valider ce paiement."
            )

        return attrs


class PaiementStatsSerializer(serializers.Serializer):

    total_paiements = serializers.IntegerField()
    paiements_valides = serializers.IntegerField()
    paiements_en_attente = serializers.IntegerField()
    montant_total = serializers.DecimalField(max_digits=12, decimal_places=2)
    montant_valide = serializers.DecimalField(max_digits=12, decimal_places=2)
    montant_en_attente = serializers.DecimalField(max_digits=12, decimal_places=2)

    montant_cotisations = serializers.DecimalField(max_digits=12, decimal_places=2)
    montant_sanctions = serializers.DecimalField(max_digits=12, decimal_places=2)
    montant_epargnes = serializers.DecimalField(max_digits=12, decimal_places=2)
    montant_assurances = serializers.DecimalField(max_digits=12, decimal_places=2)