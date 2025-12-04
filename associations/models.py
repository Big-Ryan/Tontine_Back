from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.utils import timezone

User = get_user_model()


class Association(models.Model):

    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('INACTIVE', 'Inactive'),
        ('SUSPENDED', 'Suspendue'),
    ]

    denomination = models.CharField(
        max_length=200,
        unique=True,
        verbose_name="Dénomination"
    )
    date_creation = models.DateField(
        default=timezone.now,
        verbose_name="Date de création"
    )

    frais_inscription = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Frais d'inscription (FCFA)",
        help_text="Montant en FCFA"
    )
    plafond_assurance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Plafond d'assurance (FCFA)",
        help_text="Montant maximum couvert par l'assurance"
    )

    compte_om = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name="Compte Orange Money",
        help_text="Numéro de compte Orange Money"
    )
    compte_momo = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name="Compte MTN Mobile Money",
        help_text="Numéro de compte MTN Mobile Money"
    )
    compte_bancaire = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Compte bancaire",
        help_text="Numéro de compte bancaire ou IBAN"
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ACTIVE',
        verbose_name="Statut"
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='associations_created',
        verbose_name="Créé par",
        help_text="Administrateur ayant créé cette association"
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
        verbose_name = "Association"
        verbose_name_plural = "Associations"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['denomination']),
            models.Index(fields=['statut']),
            models.Index(fields=['created_by']),
        ]

    def __str__(self):
        return f"{self.denomination} ({self.get_statut_display()})"

    @property
    def is_active(self):
        return self.statut == 'ACTIVE'

    @property
    def has_om_account(self):
        return bool(self.compte_om)

    @property
    def has_momo_account(self):
        return bool(self.compte_momo)

    @property
    def has_bank_account(self):
        return bool(self.compte_bancaire)

    def can_be_modified_by(self, user):

        if not user or not getattr(user, "is_authenticated", False):
            return False

        return user == self.created_by or user.is_super_admin

    def activate(self):
        self.statut = 'ACTIVE'
        self.save()

    def deactivate(self):
        self.statut = 'INACTIVE'
        self.save()

    def suspend(self):
        self.statut = 'SUSPENDED'
        self.save()
