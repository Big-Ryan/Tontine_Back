from rest_framework import serializers
from django.utils import timezone
from .models import Sanction
from accounts.serializers import UserSerializer


class SanctionListSerializer(serializers.ModelSerializer):
    tontine_name = serializers.CharField(source='tontine.denomination', read_only=True)
    association_name = serializers.CharField(source='tontine.association.denomination', read_only=True)
    membre_name = serializers.CharField(source='membre.get_full_name', read_only=True)
    type_sanction_display = serializers.CharField(source='get_type_sanction_display', read_only=True)
    attribuee_par_name = serializers.SerializerMethodField()

    class Meta:
        model = Sanction
        fields = [
            'id',
            'tontine',
            'tontine_name',
            'association_name',
            'membre',
            'membre_name',
            'type_sanction',
            'type_sanction_display',
            'montant_sanction',
            'date_sanction',
            'est_payee',
            'date_paiement',
            'attribuee_par',
            'attribuee_par_name',
        ]

    def get_attribuee_par_name(self, obj):
        if obj.attribuee_par:
            return obj.attribuee_par.get_full_name()
        return "Automatique"


class SanctionDetailSerializer(serializers.ModelSerializer):
    tontine_detail = serializers.SerializerMethodField()
    membre_detail = UserSerializer(source='membre', read_only=True)
    type_sanction_display = serializers.CharField(source='get_type_sanction_display', read_only=True)
    attribuee_par_detail = UserSerializer(source='attribuee_par', read_only=True)

    class Meta:
        model = Sanction
        fields = [
            'id',
            'tontine',
            'tontine_detail',
            'membre',
            'membre_detail',
            'type_sanction',
            'type_sanction_display',
            'motif',
            'montant_sanction',
            'date_sanction',
            'est_payee',
            'date_paiement',
            'attribuee_par',
            'attribuee_par_detail',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'date_sanction', 'created_at', 'updated_at']

    def get_tontine_detail(self, obj):
        return {
            'id': obj.tontine.id,
            'denomination': obj.tontine.denomination,
            'association': obj.tontine.association.denomination,
        }


class SanctionCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Sanction
        fields = [
            'tontine',
            'membre',
            'motif',
            'montant_sanction',
        ]

    def validate_tontine(self, value):
        request = self.context.get('request')

        if not value.can_be_modified_by(request.user):
            raise serializers.ValidationError(
                "Vous ne pouvez créer des sanctions que pour vos propres tontines."
            )

        return value

    def validate_membre(self, value):

        if value.role != 'MEMBER':
            raise serializers.ValidationError(
                "Seuls les membres peuvent recevoir des sanctions."
            )
        return value

    def validate(self, attrs):
        tontine = attrs.get('tontine')
        membre = attrs.get('membre')

        if not tontine.membres.filter(id=membre.id).exists():
            raise serializers.ValidationError({
                'membre': 'Le membre doit faire partie de la tontine.'
            })

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')

        validated_data['type_sanction'] = 'MANUELLE'
        validated_data['attribuee_par'] = request.user
        validated_data['date_sanction'] = timezone.now()

        return super().create(validated_data)


class SanctionStatsSerializer(serializers.Serializer):
    total_sanctions = serializers.IntegerField()
    sanctions_payees = serializers.IntegerField()
    sanctions_impayees = serializers.IntegerField()
    montant_total_sanctions = serializers.DecimalField(max_digits=12, decimal_places=2)
    montant_paye = serializers.DecimalField(max_digits=12, decimal_places=2)
    montant_impaye = serializers.DecimalField(max_digits=12, decimal_places=2)