from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import date
from tontines.models import Tontine

User = get_user_model()


class Beneficiaire(models.Model):


    tontine = models.ForeignKey(
        Tontine,
        on_delete=models.CASCADE,
        related_name='beneficiaires',
        verbose_name="Tontine",
        help_text="Tontine concernée"
    )

    membre = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='benefices',
        limit_choices_to={'role': 'MEMBER'},
        verbose_name="Membre bénéficiaire",
        help_text="Membre qui bénéficie de la tontine"
    )

    mois = models.IntegerField(
        verbose_name="Mois",
        help_text="Mois du bénéfice (1-12)",
        validators=[MinValueValidator(1)]
    )

    annee = models.IntegerField(
        verbose_name="Année",
        help_text="Année du bénéfice",
        validators=[MinValueValidator(2020)]
    )

    ordre = models.PositiveIntegerField(
        default=1,
        verbose_name="Ordre de bénéfice",
        help_text="Ordre de bénéfice dans la période (1, 2, 3...)"
    )

    montant_recu = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Montant reçu (FCFA)",
        help_text="Montant total reçu par le bénéficiaire"
    )

    date_reception = models.DateField(
        verbose_name="Date de réception",
        help_text="Date à laquelle le montant a été reçu"
    )

    est_paye = models.BooleanField(
        default=False,
        verbose_name="Est payé",
        help_text="Indique si le bénéficiaire a reçu son montant"
    )

    date_paiement_effectif = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de paiement effectif",
        help_text="Date réelle du paiement"
    )

    attribue_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='benefices_attribues',
        verbose_name="Attribué par",
        help_text="Administrateur ayant attribué manuellement (null = automatique)"
    )

    commentaire = models.TextField(
        blank=True,
        null=True,
        verbose_name="Commentaire",
        help_text="Notes ou commentaires sur ce bénéfice"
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
        verbose_name = "Bénéficiaire"
        verbose_name_plural = "Bénéficiaires"
        ordering = ['annee', 'mois', 'ordre']
        unique_together = [['tontine', 'mois', 'annee']]
        indexes = [
            models.Index(fields=['tontine']),
            models.Index(fields=['membre']),
            models.Index(fields=['mois', 'annee']),
            models.Index(fields=['est_paye']),
        ]

    def __str__(self):
        return f"{self.membre.get_full_name()} - {self.tontine.denomination} ({self.mois}/{self.annee})"

    def _calculate_expected_amount(self):

        from souscriptions.models import Souscription

        souscriptions = Souscription.objects.filter(
            tontine=self.tontine,
            est_actif=True
        )

        total_parts = sum(s.nombre_parts for s in souscriptions)

        expected_amount = total_parts * self.tontine.montant_cotisation

        return expected_amount

    def _validate_periode_matches_periodicite(self):

        date_benefice = date(self.annee, self.mois, 1)

        date_debut_mois = date(self.tontine.date_debut.year, self.tontine.date_debut.month, 1)
        date_fin_mois = date(self.tontine.date_fin.year, self.tontine.date_fin.month, 1)

        if date_benefice < date_debut_mois:
            raise ValidationError({
                'mois': f'La date du bénéfice ({self.mois}/{self.annee}) est antérieure au début de la tontine ({self.tontine.date_debut}).'
            })

        if date_benefice > date_fin_mois:
            raise ValidationError({
                'mois': f'La date du bénéfice ({self.mois}/{self.annee}) est postérieure à la fin de la tontine ({self.tontine.date_fin}).'
            })

        periodicite_mapping = {
            'QUOTIDIENNE': None,
            'HEBDOMADAIRE': None,
            'BIMENSUELLE': 0.5,
            'MENSUELLE': 1,
            'BIMESTRIELLE': 2,
            'TRIMESTRIELLE': 3,
            'SEMESTRIELLE': 6,
            'ANNUELLE': 12,
        }

        interval_mois = periodicite_mapping.get(self.tontine.periodicite)

        if interval_mois is None:
            return

        mois_depuis_debut = (date_benefice.year - date_debut_mois.year) * 12 + (
                    date_benefice.month - date_debut_mois.month)

        if interval_mois < 1:

            return

        if mois_depuis_debut % interval_mois != 0:
            raise ValidationError({
                'mois': f'Pour une périodicité {self.tontine.get_periodicite_display()}, '
                        f'le bénéfice doit être attribué tous les {int(interval_mois)} mois. '
                        f'Le mois {self.mois}/{self.annee} ne correspond pas à cette périodicité.'
            })

    def _validate_nombre_benefices_pour_membre(self):

        from souscriptions.models import Souscription

        souscriptions = Souscription.objects.filter(
            tontine=self.tontine,
            membre=self.membre,
            est_actif=True
        )

        total_parts_membre = sum(s.nombre_parts for s in souscriptions)

        if total_parts_membre == 0:
            raise ValidationError({
                'membre': 'Ce membre n\'a aucune part active dans cette tontine.'
            })

        benefices_existants = Beneficiaire.objects.filter(
            tontine=self.tontine,
            membre=self.membre
        )

        if self.pk:
            benefices_existants = benefices_existants.exclude(pk=self.pk)

        nombre_benefices = benefices_existants.count()

        if nombre_benefices >= total_parts_membre:
            raise ValidationError({
                'membre': f'Ce membre a déjà bénéficié {nombre_benefices} fois. '
                          f'Il ne peut bénéficier que {total_parts_membre} fois '
                          f'(nombre de parts souscrites).'
            })

    def clean(self):

        if self.mois < 1 or self.mois > 12:
            raise ValidationError({'mois': 'Le mois doit être entre 1 et 12.'})

        if self.membre and self.tontine:
            if not self.tontine.membres.filter(id=self.membre.id).exists():
                raise ValidationError({
                    'membre': 'Le membre doit faire partie de la tontine pour être bénéficiaire.'
                })

        if self.tontine and self.mois and self.annee:
            self._validate_periode_matches_periodicite()

        if self.membre and self.tontine:
            self._validate_nombre_benefices_pour_membre()

        if self.montant_recu and self.tontine:
            expected_amount = self._calculate_expected_amount()

            tolerance = 1

            if abs(self.montant_recu - expected_amount) > tolerance:
                raise ValidationError({
                    'montant_recu': f'Le montant reçu ({self.montant_recu} FCFA) ne correspond pas '
                                    f'au montant attendu ({expected_amount} FCFA). '
                                    f'Le montant doit être égal au nombre total de parts × montant de cotisation.'
                })

        if self.date_reception and self.tontine:
            if self.date_reception < self.tontine.date_debut:
                raise ValidationError({
                    'date_reception': 'La date de réception ne peut pas être antérieure au début de la tontine.'
                })

            if self.date_reception > self.tontine.date_fin:
                raise ValidationError({
                    'date_reception': 'La date de réception ne peut pas être postérieure à la fin de la tontine.'
                })

        if self.tontine and self.mois and self.annee and self.ordre:

            beneficiaires_periode = Beneficiaire.objects.filter(
                tontine=self.tontine,
                mois=self.mois,
                annee=self.annee
            )

            if self.pk:
                beneficiaires_periode = beneficiaires_periode.exclude(pk=self.pk)

            if beneficiaires_periode.filter(ordre=self.ordre).exists():
                raise ValidationError({
                    'ordre': f'L\'ordre {self.ordre} est déjà attribué pour cette période.'
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def marquer_comme_paye(self):

        self.est_paye = True
        self.date_paiement_effectif = timezone.now().date()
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

        if self.tontine.membres.filter(id=user.id).exists():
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