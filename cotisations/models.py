from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from decimal import Decimal

User = get_user_model()


class Cotisation(models.Model):

    tontine = models.ForeignKey(
        'tontines.Tontine',
        on_delete=models.CASCADE,
        related_name='cotisations',
        verbose_name="Tontine"
    )

    membre = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='cotisations',
        verbose_name="Membre"
    )

    souscription = models.ForeignKey(
        'souscriptions.Souscription',
        on_delete=models.CASCADE,
        related_name='cotisations',
        verbose_name="Souscription",
        help_text="La souscription liée à cette cotisation"
    )

    mois = models.PositiveSmallIntegerField(
        verbose_name="Mois",
        help_text="Mois de la période de cotisation (1-12)"
    )

    annee = models.PositiveIntegerField(
        verbose_name="Année",
        help_text="Année de la période de cotisation"
    )

    numero_periode = models.PositiveIntegerField(
        verbose_name="Numéro de période",
        help_text="Numéro séquentiel de la période dans la tontine",
        default=1
    )

    date_cotisation = models.DateField(
        verbose_name="Date de cotisation",
        help_text="Date à laquelle la cotisation a été effectuée"
    )

    date_limite = models.DateField(
        verbose_name="Date limite",
        help_text="Date limite pour payer sans être en retard"
    )

    montant = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name="Montant",
        help_text="Montant de la cotisation (nombre de parts × montant unitaire)"
    )

    est_en_retard = models.BooleanField(
        default=False,
        verbose_name="Est en retard",
        help_text="Indique si la cotisation a été payée après la date limite"
    )

    est_payee = models.BooleanField(
        default=True,
        verbose_name="Est payée",
        help_text="Indique si la cotisation a été effectivement payée"
    )

    date_paiement_effectif = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de paiement effectif",
        help_text="Date réelle du paiement (peut différer de date_cotisation)"
    )

    enregistree_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cotisations_enregistrees',
        verbose_name="Enregistrée par"
    )

    sanction_appliquee = models.ForeignKey(
        'sanctions.Sanction',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cotisation_origine',
        verbose_name="Sanction appliquée",
        help_text="Sanction générée si cotisation en retard"
    )

    commentaire = models.TextField(
        blank=True,
        verbose_name="Commentaire"
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Date de modification")

    class Meta:
        verbose_name = "Cotisation"
        verbose_name_plural = "Cotisations"
        ordering = ['-annee', '-mois', 'membre']
        unique_together = ['tontine', 'souscription', 'mois', 'annee']
        indexes = [
            models.Index(fields=['tontine', 'mois', 'annee']),
            models.Index(fields=['membre', 'est_payee']),
            models.Index(fields=['date_cotisation']),
            models.Index(fields=['est_en_retard']),
        ]

    def __str__(self):
        return f"{self.membre.get_full_name()} - {self.tontine.denomination} - {self.mois:02d}/{self.annee}"

    def save(self, *args, **kwargs):

        if self.date_paiement_effectif and self.date_limite:
            self.est_en_retard = self.date_paiement_effectif > self.date_limite
        elif self.date_cotisation and self.date_limite:
            self.est_en_retard = self.date_cotisation > self.date_limite

        super().save(*args, **kwargs)

    def get_periode_display(self):

        return f"{self.mois:02d}/{self.annee}"

    def jours_de_retard(self):

        if not self.est_en_retard:
            return 0

        date_paiement = self.date_paiement_effectif or self.date_cotisation
        if date_paiement and self.date_limite:
            delta = date_paiement - self.date_limite
            return max(0, delta.days)
        return 0

    def peut_etre_modifiee_par(self, user):

        if user.is_super_admin:
            return True

        association = self.tontine.association
        if association.created_by == user or (
                hasattr(association, 'gestionnaire') and association.gestionnaire == user):
            return True

        if self.tontine.created_by == user:
            return True

        return False

    def peut_etre_consultee_par(self, user):

        if self.peut_etre_modifiee_par(user):
            return True

        if self.membre == user:
            return True

        return False


class CotisationManquante(models.Model):

    tontine = models.ForeignKey(
        'tontines.Tontine',
        on_delete=models.CASCADE,
        related_name='cotisations_manquantes',
        verbose_name="Tontine"
    )

    membre = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='cotisations_manquantes',
        verbose_name="Membre"
    )

    souscription = models.ForeignKey(
        'souscriptions.Souscription',
        on_delete=models.CASCADE,
        related_name='cotisations_manquantes',
        verbose_name="Souscription"
    )

    mois = models.PositiveSmallIntegerField(verbose_name="Mois")
    annee = models.PositiveIntegerField(verbose_name="Année")
    numero_periode = models.PositiveIntegerField(verbose_name="Numéro de période")

    montant_du = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name="Montant dû"
    )

    date_limite_depassee = models.DateField(
        verbose_name="Date limite dépassée"
    )

    sanction_generee = models.ForeignKey(
        'sanctions.Sanction',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cotisation_manquante_origine',
        verbose_name="Sanction générée"
    )

    est_reglee = models.BooleanField(
        default=False,
        verbose_name="Est réglée",
        help_text="Indique si la cotisation manquante a finalement été payée"
    )

    date_reglement = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de règlement"
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de détection")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Date de modification")

    class Meta:
        verbose_name = "Cotisation manquante"
        verbose_name_plural = "Cotisations manquantes"
        ordering = ['-annee', '-mois']
        unique_together = ['tontine', 'membre', 'souscription', 'mois', 'annee']
        indexes = [
            models.Index(fields=['tontine', 'est_reglee']),
            models.Index(fields=['membre', 'est_reglee']),
        ]

    def __str__(self):
        return f"Manquante: {self.membre.get_full_name()} - {self.mois:02d}/{self.annee}"