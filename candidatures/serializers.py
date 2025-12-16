from rest_framework import serializers
from .models import Candidature
from associations.serializers import AssociationListSerializer
from accounts.serializers import UserSerializer


class CandidatureListSerializer(serializers.ModelSerializer):

    membre_name = serializers.CharField(source='membre.get_full_name', read_only=True)
    membre_email = serializers.CharField(source='membre.email', read_only=True)
    association_name = serializers.CharField(source='association.denomination', read_only=True)
    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    mode_paiement_display = serializers.CharField(source='get_mode_paiement_display', read_only=True)
    is_en_attente = serializers.BooleanField(read_only=True)
    is_acceptee = serializers.BooleanField(read_only=True)
    can_be_cancelled = serializers.BooleanField(read_only=True)
    can_be_processed = serializers.BooleanField(read_only=True)

    class Meta:
        model = Candidature
        fields = [
            'id',
            'membre',
            'membre_name',
            'membre_email',
            'association',
            'association_name',
            'date_candidature',
            'statut',
            'statut_display',
            'frais_payes',
            'mode_paiement',
            'mode_paiement_display',
            'date_traitement',
            'is_en_attente',
            'is_acceptee',
            'can_be_cancelled',
            'can_be_processed',
        ]


class CandidatureDetailSerializer(serializers.ModelSerializer):

    membre_detail = UserSerializer(source='membre', read_only=True)
    association_detail = AssociationListSerializer(source='association', read_only=True)
    traite_par_name = serializers.SerializerMethodField()
    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    mode_paiement_display = serializers.CharField(source='get_mode_paiement_display', read_only=True)
    is_en_attente = serializers.BooleanField(read_only=True)
    is_acceptee = serializers.BooleanField(read_only=True)
    is_refusee = serializers.BooleanField(read_only=True)
    is_annulee = serializers.BooleanField(read_only=True)
    can_be_cancelled = serializers.BooleanField(read_only=True)
    can_be_processed = serializers.BooleanField(read_only=True)

    class Meta:
        model = Candidature
        fields = [
            'id',
            'membre',
            'membre_detail',
            'association',
            'association_detail',
            'date_candidature',
            'statut',
            'statut_display',
            'frais_payes',
            'mode_paiement',
            'mode_paiement_display',
            'commentaire_membre',
            'commentaire_admin',
            'date_traitement',
            'traite_par',
            'traite_par_name',
            'created_at',
            'updated_at',
            'is_en_attente',
            'is_acceptee',
            'is_refusee',
            'is_annulee',
            'can_be_cancelled',
            'can_be_processed',
        ]
        read_only_fields = ['id', 'membre', 'date_candidature', 'date_traitement', 'traite_par', 'created_at',
                            'updated_at']

    def get_traite_par_name(self, obj):
        if obj.traite_par:
            return obj.traite_par.get_full_name()
        return None


class CandidatureCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Candidature
        fields = [
            'association',
            'frais_payes',
            'mode_paiement',
            'commentaire_membre',
        ]

    def validate_association(self, value):

        request = self.context.get('request')

        if not value.is_active:
            raise serializers.ValidationError(
                "Cette association n'accepte plus de candidatures."
            )

        if Candidature.objects.filter(
                membre=request.user,
                association=value
        ).exclude(statut='ANNULEE').exists():
            raise serializers.ValidationError(
                "Vous avez déjà une candidature en cours pour cette association."
            )

        if request.user.is_admin:
            if value.created_by == request.user:
                raise serializers.ValidationError(
                    "Vous ne pouvez pas candidater à votre propre association."
                )
            if hasattr(value, 'gestionnaire') and value.gestionnaire == request.user:
                raise serializers.ValidationError(
                    "Vous ne pouvez pas candidater à l'association que vous gérez."
                )

        return value

    def validate_frais_payes(self, value):

        if value < 0:
            raise serializers.ValidationError(
                "Les frais payés doivent être positifs."
            )
        return value

    def validate(self, attrs):

        association = attrs.get('association')
        frais_payes = attrs.get('frais_payes')
        mode_paiement = attrs.get('mode_paiement')

        if association and frais_payes != association.frais_inscription:
            raise serializers.ValidationError({
                'frais_payes': f"Les frais doivent être de {association.frais_inscription} FCFA (frais d'inscription de l'association)."
            })

        if association and mode_paiement:
            if mode_paiement == 'OM' and not association.compte_om:
                raise serializers.ValidationError({
                    'mode_paiement': "Cette association n'accepte pas les paiements Orange Money."
                })
            if mode_paiement == 'MOMO' and not association.compte_momo:
                raise serializers.ValidationError({
                    'mode_paiement': "Cette association n'accepte pas les paiements Mobile Money."
                })
            if mode_paiement == 'BANCAIRE' and not association.compte_bancaire:
                raise serializers.ValidationError({
                    'mode_paiement': "Cette association n'accepte pas les paiements bancaires."
                })

        return attrs

    def create(self, validated_data):

        request = self.context.get('request')
        validated_data['membre'] = request.user
        return super().create(validated_data)


class CandidatureProcessSerializer(serializers.Serializer):


    action = serializers.ChoiceField(choices=['ACCEPTER', 'REFUSER'], required=True)
    commentaire_admin = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):

        instance = self.context.get('instance')
        request = self.context.get('request')

        if not instance.can_be_processed:
            raise serializers.ValidationError(
                "Cette candidature ne peut plus être traitée."
            )

        if not instance.can_be_processed_by(request.user):
            raise serializers.ValidationError(
                "Seul l'admin de l'association (créateur ou gestionnaire) peut traiter cette candidature."
            )

        return attrs


class CandidatureStatsSerializer(serializers.Serializer):


    total_candidatures = serializers.IntegerField()
    en_attente = serializers.IntegerField()
    acceptees = serializers.IntegerField()
    refusees = serializers.IntegerField()
    annulees = serializers.IntegerField()