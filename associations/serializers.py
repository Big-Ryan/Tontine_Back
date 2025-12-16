from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Association

User = get_user_model()


class AssociationListSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    gestionnaire_name = serializers.SerializerMethodField()
    gestionnaire_email = serializers.SerializerMethodField()
    is_active = serializers.BooleanField(read_only=True)
    can_modify = serializers.SerializerMethodField()
    total_membres = serializers.SerializerMethodField()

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
            'gestionnaire',
            'gestionnaire_name',
            'gestionnaire_email',
            'total_membres',
            'created_at',
            'is_active',
            'can_modify'
        ]

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else "Inconnu"

    def get_gestionnaire_name(self, obj):
        return obj.gestionnaire.get_full_name() if obj.gestionnaire else "Non assigné"

    def get_gestionnaire_email(self, obj):
        return obj.gestionnaire.email if obj.gestionnaire else None

    def get_can_modify(self, obj):
        request = self.context.get('request')
        if request and request.user:
            return obj.can_be_modified_by(request.user)
        return False

    def get_total_membres(self, obj):
        return obj.membres.count()


class AssociationDetailSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()
    created_by_email = serializers.SerializerMethodField()
    gestionnaire_name = serializers.SerializerMethodField()
    gestionnaire_email = serializers.SerializerMethodField()
    gestionnaire_phone = serializers.SerializerMethodField()
    is_active = serializers.BooleanField(read_only=True)
    has_om_account = serializers.BooleanField(read_only=True)
    has_momo_account = serializers.BooleanField(read_only=True)
    has_bank_account = serializers.BooleanField(read_only=True)
    can_modify = serializers.SerializerMethodField()
    total_membres = serializers.SerializerMethodField()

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
            'reglement',
            'statut',
            'created_by',
            'created_by_name',
            'created_by_email',
            'gestionnaire',
            'gestionnaire_name',
            'gestionnaire_email',
            'gestionnaire_phone',
            'total_membres',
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

    def get_gestionnaire_name(self, obj):
        return obj.gestionnaire.get_full_name() if obj.gestionnaire else "Non assigné"

    def get_gestionnaire_email(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return obj.gestionnaire.email if obj.gestionnaire else None
        return None

    def get_gestionnaire_phone(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return obj.gestionnaire.phone if obj.gestionnaire else None
        return None

    def get_can_modify(self, obj):
        request = self.context.get('request')
        if request and request.user and request.user.is_authenticated:
            return obj.can_be_modified_by(request.user)
        return False

    def get_total_membres(self, obj):
        return obj.membres.count()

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
            'reglement',
            'statut',
            'gestionnaire',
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

    def validate_gestionnaire(self, value):
        if value:

            if value.role != 'ADMIN':
                raise serializers.ValidationError("Le gestionnaire doit avoir le rôle ADMIN.")

            if hasattr(value, 'association_geree') and value.association_geree:
                raise serializers.ValidationError(
                    f"Cet administrateur gère déjà l'association '{value.association_geree.denomination}'."
                )
        return value

    def create(self, validated_data):
        request = self.context.get('request')

        if not request.user.is_super_admin:
            raise serializers.ValidationError(
                "Seul un Super Administrateur peut créer une association."
            )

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
            'reglement',
            'statut',
            'gestionnaire',
        ]

    def validate_denomination(self, value):
        instance = self.instance
        if Association.objects.filter(denomination__iexact=value).exclude(pk=instance.pk).exists():
            raise serializers.ValidationError("Une association avec cette dénomination existe déjà.")
        return value

    def validate_gestionnaire(self, value):
        instance = self.instance

        if value:

            if value.role != 'ADMIN':
                raise serializers.ValidationError("Le gestionnaire doit avoir le rôle ADMIN.")

            existing = Association.objects.filter(
                gestionnaire=value
            ).exclude(pk=instance.pk).first()

            if existing:
                raise serializers.ValidationError(
                    f"Cet administrateur gère déjà l'association '{existing.denomination}'."
                )
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        instance = self.instance

        if not instance.can_be_modified_by(request.user):
            raise serializers.ValidationError(
                "Vous n'avez pas les droits pour modifier cette association."
            )

        return attrs


class AssociationStatusSerializer(serializers.Serializer):
    statut = serializers.ChoiceField(choices=Association.STATUS_CHOICES)

    def validate(self, attrs):
        request = self.context.get('request')
        instance = self.context.get('instance')

        if not instance.can_be_modified_by(request.user):
            raise serializers.ValidationError(
                "Vous n'avez pas les droits pour modifier le statut de cette association."
            )

        return attrs


class AssignGestionnaireSerializer(serializers.Serializer):


    gestionnaire_id = serializers.IntegerField()

    def validate_gestionnaire_id(self, value):
        try:
            user = User.objects.get(id=value)
        except User.DoesNotExist:
            raise serializers.ValidationError("Utilisateur introuvable.")

        if user.role != 'ADMIN':
            raise serializers.ValidationError("Le gestionnaire doit avoir le rôle ADMIN.")

        if hasattr(user, 'association_geree') and user.association_geree:
            raise serializers.ValidationError(
                f"Cet administrateur gère déjà l'association '{user.association_geree.denomination}'."
            )

        return value


class MemberActionSerializer(serializers.Serializer):


    membre_id = serializers.IntegerField()

    def validate_membre_id(self, value):
        try:
            user = User.objects.get(id=value)
        except User.DoesNotExist:
            raise serializers.ValidationError("Utilisateur introuvable.")

        if user.role != 'MEMBER':
            raise serializers.ValidationError("Seuls les utilisateurs avec le rôle MEMBER peuvent être ajoutés.")

        return value