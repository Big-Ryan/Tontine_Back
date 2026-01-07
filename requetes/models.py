from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.exceptions import ValidationError

User = get_user_model()


class Requete(models.Model):

    STATUT_CHOICES = [
        ('EN_ATTENTE', 'En attente'),
        ('EN_COURS', 'En cours de traitement'),
        ('RESOLU', 'Résolu'),
        ('REJETE', 'Rejeté'),
        ('CLOTURE', 'Clôturé'),
    ]

    PRIORITE_CHOICES = [
        ('BASSE', 'Basse'),
        ('NORMALE', 'Normale'),
        ('HAUTE', 'Haute'),
        ('URGENTE', 'Urgente'),
    ]

    membre = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='requetes_envoyees',
        limit_choices_to={'role': 'MEMBER'},
        verbose_name="Membre demandeur",
        help_text="Membre qui envoie la requête"
    )

    association = models.ForeignKey(
        'associations.Association',
        on_delete=models.CASCADE,
        related_name='requetes',
        verbose_name="Association",
        help_text="Association concernée par la requête"
    )

    gestionnaire = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='requetes_recues',
        limit_choices_to={'role__in': ['ADMIN', 'SUPER_ADMIN']},
        verbose_name="Gestionnaire destinataire",
        help_text="Gestionnaire qui doit traiter la requête"
    )

    numero_requete = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Numéro de requête",
        help_text="Numéro unique de la requête (généré automatiquement)"
    )

    date_requete = models.DateTimeField(
        default=timezone.now,
        verbose_name="Date de la requête",
        help_text="Date et heure de création de la requête"
    )

    motif = models.CharField(
        max_length=200,
        verbose_name="Motif",
        help_text="Titre/Sujet de la requête"
    )

    description = models.TextField(
        verbose_name="Description",
        help_text="Description détaillée de la requête"
    )

    solution_souhaitee = models.TextField(
        blank=True,
        verbose_name="Solution souhaitée",
        help_text="Solution ou résultat attendu par le membre"
    )

    priorite = models.CharField(
        max_length=20,
        choices=PRIORITE_CHOICES,
        default='NORMALE',
        verbose_name="Priorité",
        help_text="Niveau de priorité de la requête"
    )

    reponse = models.TextField(
        blank=True,
        verbose_name="Réponse",
        help_text="Réponse du gestionnaire"
    )

    date_reponse = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de réponse",
        help_text="Date et heure de la réponse"
    )

    repondu_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='requetes_repondues',
        verbose_name="Répondu par",
        help_text="Gestionnaire ayant répondu à la requête"
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='EN_ATTENTE',
        verbose_name="Statut",
        help_text="État actuel de la requête"
    )

    piece_jointe = models.FileField(
        upload_to='requetes/pieces_jointes/%Y/%m/',
        null=True,
        blank=True,
        verbose_name="Pièce jointe",
        help_text="Document ou image joint à la requête"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création (système)"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Dernière modification"
    )

    date_cloture = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de clôture",
        help_text="Date de clôture de la requête"
    )

    cloture_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='requetes_cloturees',
        verbose_name="Clôturé par"
    )

    class Meta:
        verbose_name = "Requête"
        verbose_name_plural = "Requêtes"
        ordering = ['-date_requete']
        indexes = [
            models.Index(fields=['membre', 'association']),
            models.Index(fields=['gestionnaire', 'statut']),
            models.Index(fields=['statut', 'date_requete']),
            models.Index(fields=['association', 'statut']),
            models.Index(fields=['numero_requete']),
        ]

    def __str__(self):
        return f"Requête {self.numero_requete} - {self.membre.get_full_name()} - {self.get_statut_display()}"

    def clean(self):

        super().clean()

        if self.membre and self.association:
            if not self.association.membres.filter(id=self.membre.id).exists():
                raise ValidationError({
                    'membre': "Le membre doit appartenir à l'association."
                })

        if self.gestionnaire and self.association:
            is_valid_gestionnaire = (
                    self.association.created_by == self.gestionnaire or
                    (hasattr(self.association, 'gestionnaire') and
                     self.association.gestionnaire == self.gestionnaire)
            )
            if not is_valid_gestionnaire and not self.gestionnaire.is_super_admin:
                raise ValidationError({
                    'gestionnaire': "Le gestionnaire doit gérer cette association."
                })

    def save(self, *args, **kwargs):

        if not self.numero_requete:
            from django.utils.crypto import get_random_string
            timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
            random_str = get_random_string(6, allowed_chars='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')
            self.numero_requete = f"REQ-{timestamp}-{random_str}"

        if not self.gestionnaire and self.association:
            if hasattr(self.association, 'gestionnaire') and self.association.gestionnaire:
                self.gestionnaire = self.association.gestionnaire
            else:
                self.gestionnaire = self.association.created_by

        self.full_clean()

        super().save(*args, **kwargs)

    @property
    def est_en_attente(self):

        return self.statut == 'EN_ATTENTE'

    @property
    def est_resolu(self):

        return self.statut in ['RESOLU', 'CLOTURE']

    @property
    def a_reponse(self):

        return bool(self.reponse)

    @property
    def delai_reponse(self):

        if self.date_reponse:
            delta = self.date_reponse - self.date_requete
            return delta.days
        else:

            delta = timezone.now() - self.date_requete
            return delta.days

    def repondre(self, reponse, user):

        self.reponse = reponse
        self.date_reponse = timezone.now()
        self.repondu_par = user

        if self.statut == 'EN_ATTENTE':
            self.statut = 'EN_COURS'

        self.save()

    def marquer_resolu(self, user=None):

        self.statut = 'RESOLU'
        if user:
            self.repondu_par = user
            if not self.date_reponse:
                self.date_reponse = timezone.now()
        self.save()

    def marquer_en_cours(self):

        self.statut = 'EN_COURS'
        self.save()

    def rejeter(self, motif_rejet, user):

        self.statut = 'REJETE'
        self.reponse = f"[REJETÉ] {motif_rejet}"
        self.date_reponse = timezone.now()
        self.repondu_par = user
        self.save()

    def cloturer(self, user):

        self.statut = 'CLOTURE'
        self.date_cloture = timezone.now()
        self.cloture_par = user
        self.save()

    def peut_etre_modifiee_par(self, user):

        if not user or not getattr(user, "is_authenticated", False):
            return False

        if user.is_super_admin:
            return True

        if self.membre == user and self.statut == 'EN_ATTENTE':
            return True

        if user.is_admin:
            if self.association.created_by == user:
                return True
            if hasattr(self.association, 'gestionnaire') and self.association.gestionnaire == user:
                return True

        return False

    def peut_etre_consultee_par(self, user):

        if not user or not getattr(user, "is_authenticated", False):
            return False

        if user.is_super_admin:
            return True

        if self.membre == user:
            return True

        if user.is_admin:
            if self.association.created_by == user:
                return True
            if hasattr(self.association, 'gestionnaire') and self.association.gestionnaire == user:
                return True

        return False

    def peut_repondre(self, user):

        if not user or not getattr(user, "is_authenticated", False):
            return False

        if not user.is_admin:
            return False

        if user.is_super_admin:
            return True

        if self.association.created_by == user:
            return True
        if hasattr(self.association, 'gestionnaire') and self.association.gestionnaire == user:
            return True

        return False