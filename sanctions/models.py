from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.utils import timezone
from tontines.models import Tontine

User = get_user_model()


class Sanction(models.Model):

    TYPE_SANCTION_CHOICES = [
        ('AUTOMATIQUE', 'Automatique'),
        ('RETARD_NON_BENEFICIAIRE', 'Retard de cotisation (Non bénéficiaire)'),
        ('RETARD_BENEFICIAIRE', 'Retard de cotisation (Bénéficiaire)'),
        ('MANUELLE', 'Manuelle - Attribuée par le gestionnaire'),
    ]

    tontine = models.ForeignKey(
        Tontine,
        on_delete=models.CASCADE,
        related_name='sanctions',
        verbose_name="Tontine",
        help_text="Tontine concernée par la sanction"
    )

    membre = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sanctions',
        limit_choices_to={'role': 'MEMBER'},
        verbose_name="Membre sanctionné",
        help_text="Membre ayant reçu la sanction"
    )

    type_sanction = models.CharField(
        max_length=30,
        choices=TYPE_SANCTION_CHOICES,
        verbose_name="Type de sanction",
        help_text="Type de sanction appliquée"
    )

    motif = models.TextField(
        verbose_name="Motif",
        help_text="Raison de la sanction"
    )

    montant_sanction = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Montant de la sanction (FCFA)",
        help_text="Montant à payer"
    )

    date_sanction = models.DateTimeField(
        default=timezone.now,
        verbose_name="Date de la sanction",
        help_text="Date à laquelle la sanction a été attribuée"
    )

    est_payee = models.BooleanField(
        default=False,
        verbose_name="Est payée",
        help_text="Indique si la sanction a été payée"
    )

    date_paiement = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de paiement",
        help_text="Date à laquelle la sanction a été payée"
    )

    attribuee_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sanctions_attribuees',
        verbose_name="Attribuée par",
        help_text="Administrateur ayant attribué cette sanction manuellement"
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
        verbose_name = "Sanction"
        verbose_name_plural = "Sanctions"
        ordering = ['-date_sanction']
        indexes = [
            models.Index(fields=['tontine']),
            models.Index(fields=['membre']),
            models.Index(fields=['est_payee']),
            models.Index(fields=['date_sanction']),
        ]

    def __str__(self):
        return f"Sanction {self.get_type_sanction_display()} - {self.membre.get_full_name()} ({self.montant_sanction} FCFA)"

    def marquer_comme_payee(self):

        self.est_payee = True
        self.date_paiement = timezone.now()
        self.save()

    def can_be_viewed_by(self, user):

        if user == self.membre:
            return True

        if user.is_super_admin:
            return True

        if user == self.tontine.association.created_by:
            return True

        if hasattr(self.tontine.association, 'gestionnaire') and user == self.tontine.association.gestionnaire:
            return True

        return False

    def can_be_modified_by(self, user):

        if user.is_super_admin:
            return True

        if user == self.tontine.association.created_by:
            return True

        if hasattr(self.tontine.association, 'gestionnaire') and user == self.tontine.association.gestionnaire:
            return True

        return False
