from rest_framework import serializers
from django.contrib.auth import get_user_model
from epargnes.models import CaisseEpargne, Epargne

User = get_user_model()

class CaisseEpargneListSerializer(serializers.ModelSerializer):

    association_name = serializers.CharField(source='association.denomination', read_only=True)
    membre_name = serializers.SerializerMethodField()
    type_epargne_display = serializers.CharField(source='get_type_epargne_display', read_only=True)
    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    montant_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    nombre_epargnes = serializers.IntegerField(read_only=True)
    pourcentage_objectif = serializers.SerializerMethodField()

    class Meta:
        model = CaisseEpargne
        fields = [
            'id',
            'nom',
            'type_epargne',
            'type_epargne_display',
            'association',
            'association_name',
            'membre',
            'membre_name',
            'montant_total',
            'montant_objectif',
            'pourcentage_objectif',
            'nombre_epargnes',
            'statut',
            'statut_display',
            'date_creation',
            'created_at',
        ]

    def get_membre_name(self, obj):
        if obj.membre:
            return obj.membre.get_full_name()
        return None

    def get_pourcentage_objectif(self, obj):
        return obj.pourcentage_objectif


class CaisseEpargneDetailSerializer(serializers.ModelSerializer):

    association_detail = serializers.SerializerMethodField()
    membre_detail = serializers.SerializerMethodField()
    type_epargne_display = serializers.CharField(source='get_type_epargne_display', read_only=True)
    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    montant_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    nombre_epargnes = serializers.IntegerField(read_only=True)
    pourcentage_objectif = serializers.SerializerMethodField()
    est_active = serializers.BooleanField(read_only=True)
    creee_par_name = serializers.CharField(source='creee_par.get_full_name', read_only=True)

    class Meta:
        model = CaisseEpargne
        fields = [
            'id',
            'nom',
            'type_epargne',
            'type_epargne_display',
            'association',
            'association_detail',
            'membre',
            'membre_detail',
            'montant_total',
            'montant_objectif',
            'pourcentage_objectif',
            'nombre_epargnes',
            'statut',
            'statut_display',
            'est_active',
            'date_creation',
            'date_cloture',
            'description',
            'creee_par',
            'creee_par_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_association_detail(self, obj):
        return {
            'id': obj.association.id,
            'denomination': obj.association.denomination,
        }

    def get_membre_detail(self, obj):
        if obj.membre:
            return {
                'id': obj.membre.id,
                'nom_complet': obj.membre.get_full_name(),
                'email': obj.membre.email,
            }
        return None

    def get_pourcentage_objectif(self, obj):
        return obj.pourcentage_objectif


class CaisseEpargneCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = CaisseEpargne
        fields = [
            'nom',
            'type_epargne',
            'association',
            'membre',
            'montant_objectif',
            'date_creation',
            'description',
        ]

    def validate_association(self, value):
        if not value.is_active:
            raise serializers.ValidationError("Cette association n'est pas active.")
        return value

    def validate(self, attrs):
        type_epargne = attrs.get('type_epargne')
        membre = attrs.get('membre')

        if type_epargne == 'INDIVIDUELLE' and not membre:
            raise serializers.ValidationError({
                'membre': "Le membre est obligatoire pour une caisse individuelle."
            })

        if type_epargne == 'COLLECTIVE' and membre:
            raise serializers.ValidationError({
                'membre': "Une caisse collective ne peut pas avoir de membre spécifique."
            })

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['creee_par'] = request.user
        return super().create(validated_data)

class EpargneListSerializer(serializers.ModelSerializer):

    caisse_name = serializers.CharField(source='caisse_epargne.nom', read_only=True)
    membre_name = serializers.CharField(source='membre.get_full_name', read_only=True)
    type_operation_display = serializers.CharField(source='get_type_operation_display', read_only=True)

    class Meta:
        model = Epargne
        fields = [
            'id',
            'reference',
            'caisse_epargne',
            'caisse_name',
            'membre',
            'membre_name',
            'type_operation',
            'type_operation_display',
            'montant',
            'date_epargne',
            'motif',
            'est_valide',
            'date_validation',
            'created_at',
        ]


class EpargneDetailSerializer(serializers.ModelSerializer):

    caisse_detail = serializers.SerializerMethodField()
    membre_detail = serializers.SerializerMethodField()
    type_operation_display = serializers.CharField(source='get_type_operation_display', read_only=True)
    valide_par_name = serializers.CharField(source='valide_par.get_full_name', read_only=True)
    enregistre_par_name = serializers.CharField(source='enregistre_par.get_full_name', read_only=True)

    class Meta:
        model = Epargne
        fields = [
            'id',
            'reference',
            'caisse_epargne',
            'caisse_detail',
            'membre',
            'membre_detail',
            'type_operation',
            'type_operation_display',
            'montant',
            'date_epargne',
            'motif',
            'commentaire',
            'est_valide',
            'date_validation',
            'valide_par',
            'valide_par_name',
            'enregistre_par',
            'enregistre_par_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'reference', 'created_at', 'updated_at']

    def get_caisse_detail(self, obj):
        return {
            'id': obj.caisse_epargne.id,
            'nom': obj.caisse_epargne.nom,
            'type_epargne': obj.caisse_epargne.get_type_epargne_display(),
        }

    def get_membre_detail(self, obj):
        return {
            'id': obj.membre.id,
            'nom_complet': obj.membre.get_full_name(),
            'email': obj.membre.email,
        }


class EpargneCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Epargne
        fields = [
            'caisse_epargne',
            'type_operation',
            'montant',
            'date_epargne',
            'motif',
            'commentaire',
        ]

    def validate_caisse_epargne(self, value):
        if not value.est_active:
            raise serializers.ValidationError("Cette caisse d'épargne n'est pas active.")
        return value

    def validate_montant(self, value):
        if value <= 0:
            raise serializers.ValidationError("Le montant doit être supérieur à 0.")
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        caisse = attrs.get('caisse_epargne')
        type_operation = attrs.get('type_operation')
        montant = attrs.get('montant')

        if caisse.type_epargne == 'INDIVIDUELLE':
            if caisse.membre != request.user:
                raise serializers.ValidationError({
                    'caisse_epargne': "Vous ne pouvez épargner que dans votre propre caisse."
                })

        if type_operation == 'RETRAIT':
            if montant > caisse.montant_total:
                raise serializers.ValidationError({
                    'montant': f"Fonds insuffisants. Disponible: {caisse.montant_total} FCFA"
                })

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['membre'] = request.user
        validated_data['enregistre_par'] = request.user
        return super().create(validated_data)


class EpargneStatsSerializer(serializers.Serializer):

    total_epargnes = serializers.IntegerField()
    total_depots = serializers.IntegerField()
    total_retraits = serializers.IntegerField()
    montant_total_depots = serializers.DecimalField(max_digits=12, decimal_places=2)
    montant_total_retraits = serializers.DecimalField(max_digits=12, decimal_places=2)
    solde_net = serializers.DecimalField(max_digits=12, decimal_places=2)