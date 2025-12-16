from django.db import models
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone
from associations.models import Association

User = get_user_model()


class Candidature(models.Model):

    STATUT_CHOICES = [
        ('EN_ATTENTE', 'En attente'),
        ('ACCEPTEE', 'Acceptée'),
        ('REFUSEE', 'Refusée'),
        ('ANNULEE', 'Annulée'),
    ]

    MODE_PAIEMENT_CHOICES = [
        ('OM', 'Orange Money'),
        ('MOMO', 'MTN Mobile Money'),
        ('BANCAIRE', 'Compte Bancaire'),
        ('ESPECES', 'Espèces'),
    ]

    membre = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='candidatures',
        limit_choices_to={'role': 'MEMBER'},
        verbose_name="Membre",
        help_text="Membre qui candidate"
    )

    association = models.ForeignKey(
        Association,
        on_delete=models.CASCADE,
        related_name='candidatures',
        verbose_name="Association",
        help_text="Association à laquelle le membre candidate"
    )

    date_candidature = models.DateTimeField(
        default=timezone.now,
        verbose_name="Date de candidature"
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='EN_ATTENTE',
        verbose_name="Statut"
    )

    frais_payes = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Frais payés (FCFA)",
        help_text="Correspond aux frais d'inscription de l'association"
    )

    mode_paiement = models.CharField(
        max_length=20,
        choices=MODE_PAIEMENT_CHOICES,
        verbose_name="Mode de paiement",
        help_text="Compte utilisé pour le paiement"
    )

    date_traitement = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de traitement",
        help_text="Date d'acceptation ou de refus"
    )

    traite_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='candidatures_traitees',
        verbose_name="Traité par",
        help_text="Admin ayant traité la candidature"
    )

    commentaire_membre = models.TextField(
        blank=True,
        null=True,
        verbose_name="Commentaire du membre",
        help_text="Message du membre lors de la candidature"
    )

    commentaire_admin = models.TextField(
        blank=True,
        null=True,
        verbose_name="Commentaire de l'admin",
        help_text="Raison d'acceptation ou de refus"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création (système)"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Dernière modification"
    )

    class Meta:
        verbose_name = "Candidature"
        verbose_name_plural = "Candidatures"
        ordering = ['-date_candidature']
        unique_together = [['membre', 'association']]
        indexes = [
            models.Index(fields=['membre']),
            models.Index(fields=['association']),
            models.Index(fields=['statut']),
            models.Index(fields=['date_candidature']),
        ]

    def __str__(self):
        return f"{self.membre.get_full_name()} -> {self.association.denomination} ({self.get_statut_display()})"

    def clean(self):

        if not self.pk:
            if Candidature.objects.filter(
                    membre=self.membre,
                    association=self.association
            ).exclude(statut='ANNULEE').exists():
                raise ValidationError({
                    'association': 'Vous avez déjà une candidature en cours pour cette association.'
                })

        if self.association and not self.association.is_active:
            raise ValidationError({
                'association': 'Cette association n\'accepte plus de candidatures.'
            })

        if self.membre.is_admin:

            if self.association.created_by == self.membre:
                raise ValidationError({
                    'association': 'Vous ne pouvez pas candidater à votre propre association.'
                })

            if hasattr(self.association, 'gestionnaire') and self.association.gestionnaire == self.membre:
                raise ValidationError({
                    'association': 'Vous ne pouvez pas candidater à l\'association que vous gérez.'
                })

        if self.association and self.frais_payes != self.association.frais_inscription:
            raise ValidationError({
                'frais_payes': f'Les frais doivent correspondre aux frais d\'inscription de l\'association ({self.association.frais_inscription} FCFA).'
            })

        if self.mode_paiement:
            if self.mode_paiement == 'OM' and not self.association.compte_om:
                raise ValidationError({
                    'mode_paiement': 'Cette association n\'accepte pas les paiements Orange Money.'
                })
            if self.mode_paiement == 'MOMO' and not self.association.compte_momo:
                raise ValidationError({
                    'mode_paiement': 'Cette association n\'accepte pas les paiements Mobile Money.'
                })
            if self.mode_paiement == 'BANCAIRE' and not self.association.compte_bancaire:
                raise ValidationError({
                    'mode_paiement': 'Cette association n\'accepte pas les paiements bancaires.'
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def is_en_attente(self):
        return self.statut == 'EN_ATTENTE'

    @property
    def is_acceptee(self):
        return self.statut == 'ACCEPTEE'

    @property
    def is_refusee(self):
        return self.statut == 'REFUSEE'

    @property
    def is_annulee(self):
        return self.statut == 'ANNULEE'

    @property
    def can_be_cancelled(self):
        return self.statut == 'EN_ATTENTE'

    @property
    def can_be_processed(self):
        return self.statut == 'EN_ATTENTE'

    def can_be_viewed_by(self, user):

        if user == self.membre:
            return True

        if user.is_super_admin:
            return True

        if user == self.association.created_by:
            return True

        if hasattr(self.association, 'gestionnaire') and self.association.gestionnaire == user:
            return True

        return False

    def can_be_processed_by(self, user):

        if not self.can_be_processed:
            return False

        if user.is_super_admin:
            return True

        if user == self.association.created_by:
            return True

        if hasattr(self.association, 'gestionnaire') and self.association.gestionnaire == user:
            return True

        return False

    def can_be_cancelled_by(self, user):

        return self.can_be_cancelled and user == self.membre

    def accepter(self, admin_user, commentaire=None):

        if not self.can_be_processed:
            raise ValidationError("Cette candidature ne peut plus être traitée.")

        self.statut = 'ACCEPTEE'
        self.date_traitement = timezone.now()
        self.traite_par = admin_user
        if commentaire:
            self.commentaire_admin = commentaire
        self.save()

        if self.membre.role == 'MEMBER':
            self.association.membres.add(self.membre)
            print(f" Membre {self.membre.get_full_name()} ajouté automatiquement à l'association {self.association.denomination}")

    def refuser(self, admin_user, commentaire=None):

        if not self.can_be_processed:
            raise ValidationError("Cette candidature ne peut plus être traitée.")

        self.statut = 'REFUSEE'
        self.date_traitement = timezone.now()
        self.traite_par = admin_user
        if commentaire:
            self.commentaire_admin = commentaire
        self.save()

        if self.association.membres.filter(id=self.membre.id).exists():
            self.association.membres.remove(self.membre)
            print(f"⚠️ Membre {self.membre.get_full_name()} retiré de l'association {self.association.denomination}")

    def annuler(self):

        if not self.can_be_cancelled:
            raise ValidationError("Cette candidature ne peut plus être annulée.")

        self.statut = 'ANNULEE'
        self.save()