from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from tontines.models import Tontine

User = get_user_model()


class Souscription(models.Model):

    membre = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='souscriptions',
        limit_choices_to={'role': 'MEMBER'},
        verbose_name="Membre",
        help_text="Membre qui souscrit à la tontine"
    )

    tontine = models.ForeignKey(
        Tontine,
        on_delete=models.CASCADE,
        related_name='souscriptions',
        verbose_name="Tontine",
        help_text="Tontine à laquelle le membre souscrit"
    )

    nom_souscription = models.CharField(
        max_length=200,
        verbose_name="Nom de souscription",
        help_text="Nom ou surnom pour identifier cette souscription"
    )

    nombre_parts = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        default=1,
        verbose_name="Nombre de parts",
        help_text="Nombre de parts souscrites (1 part = 1 tour de bénéfice)"
    )

    est_actif = models.BooleanField(
        default=True,
        verbose_name="Est actif",
        help_text="Indique si la souscription est active"
    )

    date_souscription = models.DateTimeField(
        default=timezone.now,
        verbose_name="Date de souscription"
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
        verbose_name = "Souscription"
        verbose_name_plural = "Souscriptions"
        ordering = ['-date_souscription']
        unique_together = [['membre', 'tontine', 'nom_souscription']]
        indexes = [
            models.Index(fields=['membre']),
            models.Index(fields=['tontine']),
            models.Index(fields=['est_actif']),
            models.Index(fields=['date_souscription']),
        ]

    def __str__(self):
        return f"{self.membre.get_full_name()} - {self.tontine.denomination} ({self.nombre_parts} parts)"

    def clean(self):

        if self.membre and self.tontine:
            if not self.tontine.association.membres.filter(id=self.membre.id).exists():
                raise ValidationError({
                    'tontine': f'Vous devez d\'abord faire partie de l\'association "{self.tontine.association.denomination}".'
                })

        if self.tontine:
            today = timezone.now().date()

            if today >= self.tontine.date_debut:
                raise ValidationError({
                    'tontine': f'La tontine a déjà démarré le {self.tontine.date_debut}. Les souscriptions sont fermées.'
                })

            if not self.tontine.est_active:
                raise ValidationError({
                    'tontine': 'Cette tontine n\'est pas active.'
                })

            if self.tontine.est_bloquee:
                raise ValidationError({
                    'tontine': 'Cette tontine est actuellement bloquée.'
                })

        if self.nombre_parts and self.nombre_parts > 10:
            raise ValidationError({
                'nombre_parts': 'Le nombre de parts ne peut pas dépasser 10.'
            })

        if self.membre and self.tontine and self.nom_souscription:
            existing = Souscription.objects.filter(
                membre=self.membre,
                tontine=self.tontine,
                nom_souscription__iexact=self.nom_souscription
            )

            if self.pk:
                existing = existing.exclude(pk=self.pk)

            if existing.exists():
                raise ValidationError({
                    'nom_souscription': 'Vous avez déjà une souscription avec ce nom pour cette tontine.'
                })

    def save(self, *args, **kwargs):
        self.full_clean()

        is_new = self.pk is None

        super().save(*args, **kwargs)

        if is_new and self.tontine:

            if not self.tontine.membres.filter(id=self.membre.id).exists():
                self.tontine.membres.add(self.membre)

    @property
    def association(self):
        return self.tontine.association

    @property
    def total_cotisation_par_periode(self):
        return self.nombre_parts * self.tontine.montant_cotisation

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

        if user == self.membre:
            return True

        if user.is_super_admin:
            return True

        return False

    def activer(self):
        self.est_actif = True
        self.save()

    def desactiver(self):
        self.est_actif = False
        self.save()