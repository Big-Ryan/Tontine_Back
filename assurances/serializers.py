from rest_framework import serializers
from django.contrib.auth import get_user_model
from assurances.models import Assurance

User = get_user_model()

class AssuranceListSerializer(serializers.ModelSerializer):

    membre_name = serializers.CharField(source='membre.get_full_name', read_only=True)
    association_name = serializers.CharField(source='association.denomination', read_only=True)
    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    montant_restant = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    pourcentage_paye = serializers.DecimalField(max_digits=5, decimal_places=2, read_only=True)

    class Meta:
        model = Assurance
        fields = [
            'id',
            'numero_police',
            'membre',
            'membre_name',
            'association',
            'association_name',
            'type_assurance',
            'montant_total',
            'montant_paye',
            'montant_restant',
            'pourcentage_paye',
            'statut',
            'statut_display',
            'est_complet',
            'date_souscription',
            'date_validation',
            'created_at',
        ]


class AssuranceDetailSerializer(serializers.ModelSerializer):

    membre_detail = serializers.SerializerMethodField()
    association_detail = serializers.SerializerMethodField()
    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    montant_restant = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    pourcentage_paye = serializers.DecimalField(max_digits=5, decimal_places=2, read_only=True)
    est_active = serializers.BooleanField(read_only=True)
    valide_par_name = serializers.CharField(source='valide_par.get_full_name', read_only=True)
    enregistre_par_name = serializers.CharField(source='enregistre_par.get_full_name', read_only=True)

    class Meta:
        model = Assurance
        fields = [
            'id',
            'numero_police',
            'membre',
            'membre_detail',
            'association',
            'association_detail',
            'type_assurance',
            'montant_total',
            'montant_paye',
            'montant_restant',
            'pourcentage_paye',
            'statut',
            'statut_display',
            'est_complet',
            'est_active',
            'date_souscription',
            'date_validation',
            'date_expiration',
            'beneficiaires',
            'commentaire',
            'valide_par',
            'valide_par_name',
            'enregistre_par',
            'enregistre_par_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'numero_police', 'created_at', 'updated_at']

    def get_membre_detail(self, obj):
        return {
            'id': obj.membre.id,
            'nom_complet': obj.membre.get_full_name(),
            'email': obj.membre.email,
        }

    def get_association_detail(self, obj):
        return {
            'id': obj.association.id,
            'denomination': obj.association.denomination,
            'plafond_assurance': obj.association.plafond_assurance,
        }


class AssuranceCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Assurance
        fields = [
            'association',
            'membre',
            'type_assurance',
            'montant_total',
            'date_souscription',
            'date_expiration',
            'beneficiaires',
            'commentaire',
        ]

    def validate_association(self, value):
        if not value.is_active:
            raise serializers.ValidationError("Cette association n'est pas active.")
        return value

    def validate_membre(self, value):
        if value.role != 'MEMBER':
            raise serializers.ValidationError("Seuls les membres peuvent souscrire à une assurance.")
        return value

    def validate_montant_total(self, value):
        if value <= 0:
            raise serializers.ValidationError("Le montant total doit être supérieur à 0.")
        return value

    def validate(self, attrs):
        association = attrs.get('association')
        membre = attrs.get('membre')
        montant_total = attrs.get('montant_total')

        if not association.membres.filter(id=membre.id).exists():
            raise serializers.ValidationError({
                'membre': "Ce membre ne fait pas partie de l'association."
            })

        if montant_total > association.plafond_assurance:
            raise serializers.ValidationError({
                'montant_total': f"Le montant ne peut pas dépasser le plafond de {association.plafond_assurance} FCFA."
            })

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['enregistre_par'] = request.user
        return super().create(validated_data)


class AssuranceUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Assurance
        fields = [
            'type_assurance',
            'date_expiration',
            'beneficiaires',
            'commentaire',
            'statut',
        ]

    def validate(self, attrs):
        request = self.context.get('request')
        instance = self.instance

        if not instance.peut_etre_modifie_par(request.user):
            raise serializers.ValidationError(
                "Vous n'avez pas les droits pour modifier cette assurance."
            )

        return attrs