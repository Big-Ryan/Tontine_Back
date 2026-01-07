from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Requete

User = get_user_model()


class MembreSimpleSerializer(serializers.ModelSerializer):

    nom_complet = serializers.CharField(source='get_full_name', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'nom_complet']
        read_only_fields = fields


class RequeteListSerializer(serializers.ModelSerializer):

    membre_name = serializers.CharField(source='membre.get_full_name', read_only=True)
    association_name = serializers.CharField(source='association.denomination', read_only=True)
    gestionnaire_name = serializers.SerializerMethodField()
    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    priorite_display = serializers.CharField(source='get_priorite_display', read_only=True)
    a_reponse = serializers.BooleanField(read_only=True)
    delai_reponse = serializers.IntegerField(read_only=True)

    class Meta:
        model = Requete
        fields = [
            'id',
            'numero_requete',
            'membre',
            'membre_name',
            'association',
            'association_name',
            'gestionnaire',
            'gestionnaire_name',
            'date_requete',
            'motif',
            'priorite',
            'priorite_display',
            'statut',
            'statut_display',
            'a_reponse',
            'delai_reponse',
            'date_reponse',
            'created_at',
        ]

    def get_gestionnaire_name(self, obj):
        if obj.gestionnaire:
            return obj.gestionnaire.get_full_name()
        return "Non assigné"


class RequeteDetailSerializer(serializers.ModelSerializer):

    membre_detail = MembreSimpleSerializer(source='membre', read_only=True)
    association_detail = serializers.SerializerMethodField()
    gestionnaire_detail = serializers.SerializerMethodField()
    repondu_par_detail = serializers.SerializerMethodField()
    cloture_par_detail = serializers.SerializerMethodField()

    statut_display = serializers.CharField(source='get_statut_display', read_only=True)
    priorite_display = serializers.CharField(source='get_priorite_display', read_only=True)
    est_en_attente = serializers.BooleanField(read_only=True)
    est_resolu = serializers.BooleanField(read_only=True)
    a_reponse = serializers.BooleanField(read_only=True)
    delai_reponse = serializers.IntegerField(read_only=True)

    class Meta:
        model = Requete
        fields = [
            'id',
            'numero_requete',
            'membre',
            'membre_detail',
            'association',
            'association_detail',
            'gestionnaire',
            'gestionnaire_detail',
            'date_requete',
            'motif',
            'description',
            'solution_souhaitee',
            'priorite',
            'priorite_display',
            'piece_jointe',
            'reponse',
            'date_reponse',
            'repondu_par',
            'repondu_par_detail',
            'statut',
            'statut_display',
            'est_en_attente',
            'est_resolu',
            'a_reponse',
            'delai_reponse',
            'date_cloture',
            'cloture_par',
            'cloture_par_detail',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'numero_requete',
            'date_requete',
            'date_reponse',
            'repondu_par',
            'date_cloture',
            'cloture_par',
            'created_at',
            'updated_at'
        ]

    def get_association_detail(self, obj):
        return {
            'id': obj.association.id,
            'denomination': obj.association.denomination,
        }

    def get_gestionnaire_detail(self, obj):
        if obj.gestionnaire:
            return {
                'id': obj.gestionnaire.id,
                'nom_complet': obj.gestionnaire.get_full_name(),
                'email': obj.gestionnaire.email,
            }
        return None

    def get_repondu_par_detail(self, obj):
        if obj.repondu_par:
            return {
                'id': obj.repondu_par.id,
                'nom_complet': obj.repondu_par.get_full_name(),
            }
        return None

    def get_cloture_par_detail(self, obj):
        if obj.cloture_par:
            return {
                'id': obj.cloture_par.id,
                'nom_complet': obj.cloture_par.get_full_name(),
            }
        return None


class RequeteCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Requete
        fields = [
            'association',
            'gestionnaire',
            'motif',
            'description',
            'solution_souhaitee',
            'priorite',
            'piece_jointe',
        ]

    def validate_association(self, value):

        if not value.is_active:
            raise serializers.ValidationError(
                "Cette association n'est pas active."
            )
        return value

    def validate_gestionnaire(self, value):

        if value and not value.is_admin:
            raise serializers.ValidationError(
                "Le destinataire doit être un administrateur."
            )
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        association = attrs.get('association')
        gestionnaire = attrs.get('gestionnaire')

        if not association.membres.filter(id=request.user.id).exists():
            raise serializers.ValidationError({
                'association': "Vous devez être membre de cette association pour envoyer une requête."
            })

        if gestionnaire:
            is_valid = (
                    association.created_by == gestionnaire or
                    (hasattr(association, 'gestionnaire') and
                     association.gestionnaire == gestionnaire) or
                    gestionnaire.is_super_admin
            )

            if not is_valid:
                raise serializers.ValidationError({
                    'gestionnaire': "Ce gestionnaire ne gère pas cette association."
                })

        return attrs

    def create(self, validated_data):
        request = self.context.get('request')

        validated_data['membre'] = request.user

        return super().create(validated_data)


class RequeteUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Requete
        fields = [
            'motif',
            'description',
            'solution_souhaitee',
            'priorite',
            'piece_jointe',
        ]

    def validate(self, attrs):
        request = self.context.get('request')
        instance = self.instance

        if not instance.peut_etre_modifiee_par(request.user):
            raise serializers.ValidationError(
                "Vous ne pouvez pas modifier cette requête."
            )

        if instance.statut != 'EN_ATTENTE':
            raise serializers.ValidationError(
                "Seules les requêtes en attente peuvent être modifiées."
            )

        return attrs


class RequeteReponseSerializer(serializers.Serializer):

    reponse = serializers.CharField(
        required=True,
        help_text="Texte de la réponse"
    )

    changer_statut = serializers.ChoiceField(
        choices=['EN_COURS', 'RESOLU', 'REJETE'],
        required=False,
        help_text="Nouveau statut (optionnel)"
    )

    def validate_reponse(self, value):
        if not value or len(value.strip()) < 10:
            raise serializers.ValidationError(
                "La réponse doit contenir au moins 10 caractères."
            )
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        requete = self.context.get('requete')

        if not requete.peut_repondre(request.user):
            raise serializers.ValidationError(
                "Vous n'avez pas les droits pour répondre à cette requête."
            )

        return attrs


class RequeteChangerStatutSerializer(serializers.Serializer):

    statut = serializers.ChoiceField(
        choices=Requete.STATUT_CHOICES,
        required=True,
        help_text="Nouveau statut"
    )

    commentaire = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text="Commentaire sur le changement de statut"
    )

    def validate(self, attrs):
        request = self.context.get('request')
        requete = self.context.get('requete')

        if not requete.peut_repondre(request.user):
            raise serializers.ValidationError(
                "Vous n'avez pas les droits pour modifier le statut de cette requête."
            )

        return attrs


class RequeteStatsSerializer(serializers.Serializer):

    total_requetes = serializers.IntegerField()
    requetes_en_attente = serializers.IntegerField()
    requetes_en_cours = serializers.IntegerField()
    requetes_resolues = serializers.IntegerField()
    requetes_rejetees = serializers.IntegerField()
    requetes_cloturees = serializers.IntegerField()

    delai_moyen_reponse = serializers.FloatField()
    taux_resolution = serializers.FloatField()

    requetes_par_priorite = serializers.DictField()

    requetes_anciennes_sans_reponse = serializers.IntegerField()