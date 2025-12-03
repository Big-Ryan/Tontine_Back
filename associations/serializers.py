from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Association

User = get_user_model()


class AssociationListSerializer(serializers.ModelSerializer):

    created_by_name = serializers.SerializerMethodField()
    is_active = serializers.BooleanField(read_only=True)
    can_modify = serializers.SerializerMethodField()

    class Meta:
        model = Association
        fields = [
            'id',
            'denomination',
            'date_creation',
            'statut',
            'frais_inscription',
            'plafond_assurance',
            'created_by',
            'created_by_name',
            'created_at',
            'is_active',
            'can_modify'
        ]

    def get_created_by_name(self, obj):

        return obj.created_by.get_full_name() if obj.created_by else "Inconnu"

    def get_can_modify(self, obj):

        request = self.context.get('request')
        if request and request.user:
            return obj.can_be_modified_by(request.user)
        return False


class AssociationDetailSerializer(serializers.ModelSerializer):

    created_by_name = serializers.SerializerMethodField()
    created_by_email = serializers.SerializerMethodField()
    is_active = serializers.BooleanField(read_only=True)
    has_om_account = serializers.BooleanField(read_only=True)
    has_momo_account = serializers.BooleanField(read_only=True)
    has_bank_account = serializers.BooleanField(read_only=True)
    can_modify = serializers.SerializerMethodField()

    compte_om = serializers.SerializerMethodField()
    compte_momo = serializers.SerializerMethodField()
    compte_bancaire = serializers.SerializerMethodField()

    class Meta:
        model = Association
        fields = [
            'id',
            'denomination',
            'date_creation',
            'frais_inscription',
            'plafond_assurance',
            'compte_om',
            'compte_momo',
            'compte_bancaire',
            'statut',
            'created_by',
            'created_by_name',
            'created_by_email',
            'created_at',
            'updated_at',
            'is_active',
            'has_om_account',
            'has_momo_account',
            'has_bank_account',
            'can_modify'
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else "Inconnu"

    def get_created_by_email(self, obj):

        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return obj.created_by.email if obj.created_by else ""
        return None

    def get_can_modify(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return obj.can_be_modified_by(request.user)
        return False

    def get_compte_om(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return obj.compte_om
        return None

    def get_compte_momo(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return obj.compte_momo
        return None

    def get_compte_bancaire(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return obj.compte_bancaire
        return None


class AssociationCreateSerializer(serializers.ModelSerializer):


    class Meta:
        model = Association
        fields = [
            'denomination',
            'date_creation',
            'frais_inscription',
            'plafond_assurance',
            'compte_om',
            'compte_momo',
            'compte_bancaire',
            'statut',
        ]

    def validate_denomination(self, value):

        if Association.objects.filter(denomination__iexact=value).exists():
            raise serializers.ValidationError("Une association avec cette dénomination existe déjà.")
        return value

    def validate_frais_inscription(self, value):

        if value < 0:
            raise serializers.ValidationError("Les frais d'inscription doivent être positifs.")
        return value

    def validate_plafond_assurance(self, value):

        if value < 0:
            raise serializers.ValidationError("Le plafond d'assurance doit être positif.")
        return value

    def create(self, validated_data):

        request = self.context.get('request')
        validated_data['created_by'] = request.user
        return super().create(validated_data)


class AssociationUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Association
        fields = [
            'denomination',
            'date_creation',
            'frais_inscription',
            'plafond_assurance',
            'compte_om',
            'compte_momo',
            'compte_bancaire',
            'statut',
        ]

    def validate_denomination(self, value):

        instance = self.instance
        if Association.objects.filter(denomination__iexact=value).exclude(pk=instance.pk).exists():
            raise serializers.ValidationError("Une association avec cette dénomination existe déjà.")
        return value

    def validate(self, attrs):

        request = self.context.get('request')
        instance = self.instance

        if not instance.can_be_modified_by(request.user):
            raise serializers.ValidationError(
                "Vous ne pouvez modifier que les associations que vous avez créées."
            )

        return attrs


class AssociationStatusSerializer(serializers.Serializer):

    statut = serializers.ChoiceField(choices=Association.STATUS_CHOICES)

    def validate(self, attrs):
        request = self.context.get('request')
        instance = self.context.get('instance')

        if not instance.can_be_modified_by(request.user):
            raise serializers.ValidationError(
                "Vous ne pouvez modifier que les associations que vous avez créées."
            )

        return attrs