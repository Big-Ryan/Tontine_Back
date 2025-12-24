from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from associations.models import Association

User = get_user_model()


class Tontine(models.Model):

    PERIODICITE_CHOICES = [
        ('QUOTIDIENNE', 'Quotidienne'),
        ('HEBDOMADAIRE', 'Hebdomadaire'),
        ('BIMENSUELLE', 'Bimensuelle'),
        ('MENSUELLE', 'Mensuelle'),
        ('BIMESTRIELLE', 'Bimestrielle'),
        ('TRIMESTRIELLE', 'Trimestrielle'),
        ('SEMESTRIELLE', 'Semestrielle'),
        ('ANNUELLE', 'Annuelle'),
    ]

    association = models.ForeignKey(
        Association,
        on_delete=models.CASCADE,
        related_name='tontines',
        verbose_name="Association",
        help_text="Association à laquelle appartient cette tontine"
    )

    denomination = models.CharField(
        max_length=200,
        verbose_name="Dénomination",
        help_text="Nom de la tontine"
    )

    membres = models.ManyToManyField(
        User,
        related_name='tontines_membre',
        blank=True,
        verbose_name="Membres de la tontine",
        help_text="Membres participant à cette tontine",
        limit_choices_to={'role': 'MEMBER'}
    )

    periodicite = models.CharField(
        max_length=20,
        choices=PERIODICITE_CHOICES,
        verbose_name="Périodicité",
        help_text="Fréquence des cotisations"
    )

    date_debut = models.DateField(
        verbose_name="Date de début",
        help_text="Date de démarrage de la tontine"
    )

    date_fin = models.DateField(
        verbose_name="Date de fin",
        help_text="Date de fin prévue de la tontine"
    )

    date_butoir = models.DateField(
        verbose_name="Date butoir",
        help_text="Date limite pour les cotisations"
    )

    montant_cotisation = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Montant de cotisation (FCFA)",
        help_text="Montant à cotiser par membre et par période"
    )

    sanction_non_beneficiee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        null=True,
        blank=True,
        verbose_name="Sanction non bénéficiée (FCFA)",
        help_text="Montant de la sanction pour non-bénéficiaire en retard"
    )

    sanction_beneficiee = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        null=True,
        blank=True,
        verbose_name="Sanction bénéficiée (FCFA)",
        help_text="Montant de la sanction pour bénéficiaire en retard (généralement le double)"
    )

    est_active = models.BooleanField(
        default=True,
        verbose_name="Est active",
        help_text="Indique si la tontine est actuellement active"
    )

    est_bloquee = models.BooleanField(
        default=False,
        verbose_name="Est bloquée",
        help_text="Indique si la tontine est temporairement bloquée"
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='tontines_created',
        verbose_name="Créé par",
        help_text="Administrateur ayant créé cette tontine"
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
        verbose_name = "Tontine"
        verbose_name_plural = "Tontines"
        ordering = ['-created_at']
        unique_together = [['association', 'denomination']]
        indexes = [
            models.Index(fields=['denomination']),
            models.Index(fields=['association']),
            models.Index(fields=['est_active']),
            models.Index(fields=['created_by']),
            models.Index(fields=['date_debut']),
        ]

    def __str__(self):
        return f"{self.denomination} - {self.association.denomination}"

    def clean(self):
        if self.date_debut and self.date_fin and self.date_debut >= self.date_fin:
            raise ValidationError({
                'date_fin': 'La date de fin doit être postérieure à la date de début.'
            })

        if self.date_butoir:
            if self.date_debut and self.date_butoir < self.date_debut:
                raise ValidationError({
                    'date_butoir': 'La date butoir ne peut pas être antérieure à la date de début.'
                })
            if self.date_fin and self.date_butoir > self.date_fin:
                raise ValidationError({
                    'date_butoir': 'La date butoir ne peut pas être postérieure à la date de fin.'
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def is_active(self):
        return self.est_active and not self.est_bloquee

    @property
    def is_ongoing(self):

        today = timezone.now().date()
        return self.date_debut <= today <= self.date_fin and self.est_active and not self.est_bloquee

    @property
    def is_finished(self):

        today = timezone.now().date()
        return today > self.date_fin

    @property
    def has_started(self):

        today = timezone.now().date()
        return today >= self.date_debut

    @property
    def can_subscribe(self):

        today = timezone.now().date()
        return today < self.date_debut and self.est_active and not self.est_bloquee

    @property
    def days_remaining(self):
        if self.is_finished:
            return 0
        today = timezone.now().date()
        return (self.date_fin - today).days

    @property
    def has_sanctions(self):
        return bool(self.sanction_non_beneficiee or self.sanction_beneficiee)

    @property
    def total_membres(self):

        return self.membres.count()

    def can_be_modified_by(self, user):

        if not user or not getattr(user, "is_authenticated", False):
            return False

        if user.is_super_admin:
            return True

        if user == self.association.created_by:
            return True

        if hasattr(self.association, 'gestionnaire') and self.association.gestionnaire == user:
            return True

        return False

    def can_manage_members(self, user):

        return self.can_be_modified_by(user)

    def add_member(self, user):

        if user.role != 'MEMBER':
            raise ValidationError("Seuls les membres peuvent rejoindre une tontine.")

        if not self.association.membres.filter(id=user.id).exists():
            raise ValidationError("Le membre doit d'abord faire partie de l'association.")

        if not self.can_subscribe:
            raise ValidationError("La tontine a déjà démarré, les souscriptions sont fermées.")

        self.membres.add(user)
        return True

    def remove_member(self, user):

        self.membres.remove(user)
        return True

    def activate(self):
        self.est_active = True
        self.est_bloquee = False
        self.save()

    def deactivate(self):
        self.est_active = False
        self.save()

    def block(self):
        self.est_bloquee = True
        self.save()

    def unblock(self):
        self.est_bloquee = False
        self.save()