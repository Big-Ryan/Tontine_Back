from rest_framework import serializers
from django.utils import timezone
from .models import Souscription
from tontines.models import Tontine
from candidatures.models import Candidature
from tontines.serializers import TontineListSerializer
from accounts.serializers import UserSerializer


class SouscriptionListSerializer(serializers.ModelSerializer):

    membre_name = serializers.CharField(source='membre.get_full_name', read_only=True)
    membre_email = serializers.CharField(source='membre.email', read_only=True)
    tontine_name = serializers.CharField(source='tontine.denomination', read_only=True)
    association_name = serializers.CharField(source='tontine.association.denomination', read_only=True)

    class Meta:
        model = Souscription
        fields = [
            'id',
            'membre',
            'membre_name',
            'membre_email',
            'tontine',
            'tontine_name',
            'association_name',
            'nom_souscription',
            'nombre_parts',
            'est_actif',
            'date_souscription',
        ]


class SouscriptionDetailSerializer(serializers.ModelSerializer):

    membre_detail = UserSerializer(source='membre', read_only=True)
    tontine_detail = TontineListSerializer(source='tontine', read_only=True)
    association_name = serializers.CharField(source='tontine.association.denomination', read_only=True)
    total_cotisation_par_periode = serializers.IntegerField(read_only=True)

    class Meta:
        model = Souscription
        fields = [
            'id',
            'membre',
            'membre_detail',
            'tontine',
            'tontine_detail',
            'association_name',
            'nom_souscription',
            'nombre_parts',
            'total_cotisation_par_periode',
            'est_actif',
            'date_souscription',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'membre', 'date_souscription', 'created_at', 'updated_at']


class SouscriptionCreateSerializer(serializers.ModelSerializer):


    class Meta:
        model = Souscription
        fields = [
            'tontine',
            'nom_souscription',
            'nombre_parts',
        ]

    def validate_tontine(self, value):

        request = self.context.get('request')

        if not value.est_active:
            raise serializers.ValidationError(
                "Cette tontine n'est pas active."
            )

        if value.est_bloquee:
            raise serializers.ValidationError(
                "Cette tontine est actuellement bloquée."
            )

        association = value.association
        try:
            candidature = Candidature.objects.get(
                membre=request.user,
                association=association,
                statut='ACCEPTEE'
            )
        except Candidature.DoesNotExist:
            raise serializers.ValidationError(
                f"Vous devez d'abord avoir une candidature acceptée pour l'association \"{association.denomination}\"."
            )

        return value

    def validate_nom_souscription(self, value):

        if not value or len(value.strip()) < 2:
            raise serializers.ValidationError(
                "Le nom de souscription doit contenir au moins 2 caractères."
            )
        return value.strip()

    def validate_nombre_parts(self, value):

        if value < 1:
            raise serializers.ValidationError(
                "Le nombre de parts doit être au moins 1."
            )
        if value > 10:
            raise serializers.ValidationError(
                "Le nombre de parts ne peut pas dépasser 10."
            )
        return value

    def validate(self, attrs):

        request = self.context.get('request')
        tontine = attrs.get('tontine')
        nom_souscription = attrs.get('nom_souscription')

        if Souscription.objects.filter(
                membre=request.user,
                tontine=tontine,
                nom_souscription__iexact=nom_souscription
        ).exists():
            raise serializers.ValidationError({
                'nom_souscription': 'Vous avez déjà une souscription avec ce nom pour cette tontine.'
            })

        return attrs

    def create(self, validated_data):

        request = self.context.get('request')
        validated_data['membre'] = request.user
        return super().create(validated_data)


class SouscriptionUpdateSerializer(serializers.ModelSerializer):


    class Meta:
        model = Souscription
        fields = [
            'nom_souscription',
            'nombre_parts',
            'est_actif',
        ]

    def validate_nom_souscription(self, value):

        instance = self.instance
        if Souscription.objects.filter(
                membre=instance.membre,
                tontine=instance.tontine,
                nom_souscription__iexact=value
        ).exclude(pk=instance.pk).exists():
            raise serializers.ValidationError(
                "Vous avez déjà une souscription avec ce nom pour cette tontine."
            )
        return value

    def validate_nombre_parts(self, value):

        if value < 1:
            raise serializers.ValidationError(
                "Le nombre de parts doit être au moins 1."
            )
        if value > 10:
            raise serializers.ValidationError(
                "Le nombre de parts ne peut pas dépasser 10."
            )
        return value

    def validate(self, attrs):

        request = self.context.get('request')
        instance = self.instance

        if not instance.can_be_modified_by(request.user):
            raise serializers.ValidationError(
                "Vous ne pouvez modifier que vos propres souscriptions."
            )

        return attrs


class SouscriptionStatsSerializer(serializers.Serializer):

    total_souscriptions = serializers.IntegerField()
    souscriptions_actives = serializers.IntegerField()
    souscriptions_inactives = serializers.IntegerField()
    total_parts = serializers.IntegerField()