from rest_framework import serializers
from django.utils import timezone
from .models import Tontine
from associations.serializers import AssociationListSerializer


class TontineListSerializer(serializers.ModelSerializer):

    association_name = serializers.CharField(source='association.denomination', read_only=True)
    created_by_name = serializers.SerializerMethodField()
    periodicite_display = serializers.CharField(source='get_periodicite_display', read_only=True)
    is_ongoing = serializers.BooleanField(read_only=True)
    is_finished = serializers.BooleanField(read_only=True)
    has_started = serializers.BooleanField(read_only=True)
    can_subscribe = serializers.BooleanField(read_only=True)
    days_remaining = serializers.IntegerField(read_only=True)
    can_modify = serializers.SerializerMethodField()
    total_membres = serializers.IntegerField(read_only=True)

    class Meta:
        model = Tontine
        fields = [
            'id',
            'denomination',
            'association',
            'association_name',
            'periodicite',
            'periodicite_display',
            'date_debut',
            'date_fin',
            'montant_cotisation',
            'est_active',
            'est_bloquee',
            'created_by',
            'created_by_name',
            'created_at',
            'is_ongoing',
            'is_finished',
            'has_started',
            'can_subscribe',
            'days_remaining',
            'can_modify',
            'total_membres',
        ]

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else "Inconnu"

    def get_can_modify(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return obj.can_be_modified_by(request.user)
        return False


class TontineDetailSerializer(serializers.ModelSerializer):

    association_detail = AssociationListSerializer(source='association', read_only=True)
    created_by_name = serializers.SerializerMethodField()
    created_by_email = serializers.SerializerMethodField()
    periodicite_display = serializers.CharField(source='get_periodicite_display', read_only=True)
    is_ongoing = serializers.BooleanField(read_only=True)
    is_finished = serializers.BooleanField(read_only=True)
    has_started = serializers.BooleanField(read_only=True)
    can_subscribe = serializers.BooleanField(read_only=True)
    days_remaining = serializers.IntegerField(read_only=True)
    has_sanctions = serializers.BooleanField(read_only=True)
    can_modify = serializers.SerializerMethodField()
    total_membres = serializers.IntegerField(read_only=True)

    class Meta:
        model = Tontine
        fields = [
            'id',
            'association',
            'association_detail',
            'denomination',
            'periodicite',
            'periodicite_display',
            'date_debut',
            'date_fin',
            'date_butoir',
            'montant_cotisation',
            'sanction_non_beneficiee',
            'sanction_beneficiee',
            'est_active',
            'est_bloquee',
            'created_by',
            'created_by_name',
            'created_by_email',
            'created_at',
            'updated_at',
            'is_ongoing',
            'is_finished',
            'has_started',  # ✨ NOUVEAU
            'can_subscribe',  # ✨ NOUVEAU
            'days_remaining',
            'has_sanctions',
            'can_modify',
            'total_membres',  # ✨ NOUVEAU
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else "Inconnu"

    def get_created_by_email(self, obj):
        return obj.created_by.email if obj.created_by else ""

    def get_can_modify(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return obj.can_be_modified_by(request.user)
        return False


class TontineCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Tontine
        fields = [
            'association',
            'denomination',
            'periodicite',
            'date_debut',
            'date_fin',
            'date_butoir',
            'montant_cotisation',
            'sanction_non_beneficiee',
            'sanction_beneficiee',
            'est_active',
            'est_bloquee',
        ]

    def validate_montant_cotisation(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Le montant de cotisation doit être supérieur à 0."
            )
        return value

    def validate_association(self, value):
        request = self.context.get('request')

        if not value.is_active:
            raise serializers.ValidationError(
                "Vous ne pouvez pas créer une tontine pour une association inactive."
            )

        is_authorized = (
            value.created_by == request.user or
            (hasattr(value, 'gestionnaire') and value.gestionnaire == request.user) or
            request.user.is_super_admin
        )

        if not is_authorized:
            raise serializers.ValidationError(
                "Vous ne pouvez créer des tontines que pour les associations que vous créez ou gérez."
            )

        return value

    def validate_denomination(self, value):
        association_id = self.initial_data.get('association')
        if association_id:
            if Tontine.objects.filter(
                    association_id=association_id,
                    denomination__iexact=value
            ).exists():
                raise serializers.ValidationError(
                    "Une tontine avec cette dénomination existe déjà dans cette association."
                )
        return value

    def validate_date_debut(self, value):
        min_date = timezone.now().date() - timezone.timedelta(days=30)
        if value < min_date:
            raise serializers.ValidationError(
                "La date de début ne peut pas être antérieure à 30 jours."
            )
        return value

    def validate_date_fin(self, value):
        if value <= timezone.now().date():
            raise serializers.ValidationError(
                "La date de fin doit être dans le futur."
            )
        return value

    def validate(self, attrs):
        date_debut = attrs.get('date_debut')
        date_fin = attrs.get('date_fin')
        date_butoir = attrs.get('date_butoir')

        if date_debut and date_fin:
            if date_debut >= date_fin:
                raise serializers.ValidationError({
                    'date_fin': 'La date de fin doit être postérieure à la date de début.'
                })

        if date_butoir:
            if date_debut and date_butoir < date_debut:
                raise serializers.ValidationError({
                    'date_butoir': 'La date butoir ne peut pas être antérieure à la date de début.'
                })
            if date_fin and date_butoir > date_fin:
                raise serializers.ValidationError({
                    'date_butoir': 'La date butoir ne peut pas être postérieure à la date de fin.'
                })

        sanction_non_beneficiee = attrs.get('sanction_non_beneficiee')
        sanction_beneficiee = attrs.get('sanction_beneficiee')

        if sanction_non_beneficiee and sanction_non_beneficiee < 0:
            raise serializers.ValidationError({
                'sanction_non_beneficiee': 'La sanction ne peut pas être négative.'
            })

        if sanction_beneficiee and sanction_beneficiee < 0:
            raise serializers.ValidationError({
                'sanction_beneficiee': 'La sanction ne peut pas être négative.'
            })

        if sanction_non_beneficiee and not sanction_beneficiee:
            attrs['sanction_beneficiee'] = sanction_non_beneficiee * 2

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['created_by'] = request.user
        return super().create(validated_data)


class TontineUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Tontine
        fields = [
            'denomination',
            'periodicite',
            'date_debut',
            'date_fin',
            'date_butoir',
            'montant_cotisation',
            'sanction_non_beneficiee',
            'sanction_beneficiee',
            'est_active',
            'est_bloquee',
        ]

    def validate_denomination(self, value):
        instance = self.instance
        if Tontine.objects.filter(
                association=instance.association,
                denomination__iexact=value
        ).exclude(pk=instance.pk).exists():
            raise serializers.ValidationError(
                "Une tontine avec cette dénomination existe déjà dans cette association."
            )
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        instance = self.instance

        if not instance.can_be_modified_by(request.user):
            raise serializers.ValidationError(
                "Vous ne pouvez modifier que les tontines de vos propres associations."
            )

        date_debut = attrs.get('date_debut', instance.date_debut)
        date_fin = attrs.get('date_fin', instance.date_fin)
        date_butoir = attrs.get('date_butoir', instance.date_butoir)

        if date_debut and date_fin and date_debut >= date_fin:
            raise serializers.ValidationError({
                'date_fin': 'La date de fin doit être postérieure à la date de début.'
            })

        if date_butoir:
            if date_debut and date_butoir < date_debut:
                raise serializers.ValidationError({
                    'date_butoir': 'La date butoir ne peut pas être antérieure à la date de début.'
                })
            if date_fin and date_butoir > date_fin:
                raise serializers.ValidationError({
                    'date_butoir': 'La date butoir ne peut pas être postérieure à la date de fin.'
                })

        return attrs


class TontineStatusSerializer(serializers.Serializer):

    est_active = serializers.BooleanField(required=False)
    est_bloquee = serializers.BooleanField(required=False)

    def validate(self, attrs):
        request = self.context.get('request')
        instance = self.context.get('instance')

        if not instance.can_be_modified_by(request.user):
            raise serializers.ValidationError(
                "Vous ne pouvez modifier que les tontines de vos propres associations."
            )

        if 'est_active' not in attrs and 'est_bloquee' not in attrs:
            raise serializers.ValidationError(
                "Vous devez fournir au moins un statut à modifier."
            )

        return attrs


class TontineStatsSerializer(serializers.Serializer):

    total_tontines = serializers.IntegerField()
    tontines_actives = serializers.IntegerField()
    tontines_bloquees = serializers.IntegerField()
    tontines_en_cours = serializers.IntegerField()
    tontines_terminees = serializers.IntegerField()


class TontineMembersResponseSerializer(serializers.Serializer):
    tontine = serializers.DictField()
    total_membres = serializers.IntegerField()
    membres = serializers.ListField()