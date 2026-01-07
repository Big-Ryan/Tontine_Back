from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal

User = get_user_model()


class Paiement(models.Model):

    TYPE_PAIEMENT_CHOICES = [
        ('COTISATION', 'Cotisation'),
        ('SANCTION', 'Sanction'),
        ('EPARGNE', 'Épargne'),
        ('ASSURANCE', 'Assurance'),
        ('MIXTE', 'Mixte (Multiple)'),
    ]

    membre = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='paiements',
        verbose_name="Membre",
        help_text="Membre effectuant le paiement"
    )

    association = models.ForeignKey(
        'associations.Association',
        on_delete=models.CASCADE,
        related_name='paiements',
        verbose_name="Association",
        help_text="Association concernée par le paiement"
    )

    type_paiement = models.CharField(
        max_length=20,
        choices=TYPE_PAIEMENT_CHOICES,
        verbose_name="Type de paiement",
        help_text="Nature du paiement"
    )

    montant = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name="Montant total (FCFA)",
        help_text="Montant total du paiement"
    )

    mode_paiement = models.CharField(
        max_length=50,
        verbose_name="Mode de paiement",
        help_text="Compte utilisé pour le paiement (OM, MOMO, Bancaire)"
    )

    date_paiement = models.DateTimeField(
        default=timezone.now,
        verbose_name="Date du paiement",
        help_text="Date et heure du paiement"
    )

    lieu = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name="Lieu",
        help_text="Lieu où le paiement a été effectué"
    )

    est_valide = models.BooleanField(
        default=False,
        verbose_name="Est validé",
        help_text="Indique si le paiement a été validé par un gestionnaire"
    )

    date_validation = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de validation",
        help_text="Date de validation du paiement"
    )

    valide_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='paiements_valides',
        verbose_name="Validé par",
        help_text="Gestionnaire ayant validé le paiement"
    )

    cotisations = models.ManyToManyField(
        'cotisations.Cotisation',
        blank=True,
        related_name='paiements',
        verbose_name="Cotisations",
        help_text="Cotisations payées avec ce paiement"
    )

    sanctions = models.ManyToManyField(
        'sanctions.Sanction',
        blank=True,
        related_name='paiements',
        verbose_name="Sanctions",
        help_text="Sanctions payées avec ce paiement"
    )

    epargnes = models.ManyToManyField(
        'epargnes.Epargne',
        blank=True,
        related_name='paiements',
        verbose_name="Épargnes",
        help_text="Épargnes constituées avec ce paiement"
    )

    assurances = models.ManyToManyField(
        'assurances.Assurance',
        blank=True,
        related_name='paiements',
        verbose_name="Assurances",
        help_text="Assurances payées avec ce paiement"
    )

    reference = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Référence",
        help_text="Référence unique du paiement"
    )

    commentaire = models.TextField(
        blank=True,
        verbose_name="Commentaire",
        help_text="Commentaire ou notes sur le paiement"
    )

    enregistre_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='paiements_enregistres',
        verbose_name="Enregistré par",
        help_text="Personne ayant enregistré le paiement"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Dernière modification"
    )

    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"
        ordering = ['-date_paiement']
        indexes = [
            models.Index(fields=['membre', 'association']),
            models.Index(fields=['date_paiement']),
            models.Index(fields=['est_valide']),
            models.Index(fields=['reference']),
            models.Index(fields=['type_paiement']),
        ]

    def __str__(self):
        return f"Paiement {self.reference} - {self.membre.get_full_name()} - {self.montant} FCFA"

    def save(self, *args, **kwargs):

        if not self.reference:
            from django.utils.crypto import get_random_string
            timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
            random_str = get_random_string(6, allowed_chars='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')
            self.reference = f"PAY-{timestamp}-{random_str}"

        super().save(*args, **kwargs)

    def valider(self, user):

        self.est_valide = True
        self.date_validation = timezone.now()
        self.valide_par = user
        self.save()

    def annuler_validation(self):

        self.est_valide = False
        self.date_validation = None
        self.valide_par = None
        self.save()

    def peut_etre_modifie_par(self, user):

        if not user or not getattr(user, "is_authenticated", False):
            return False

        if user.is_super_admin:
            return True

        if self.association.created_by == user:
            return True

        if hasattr(self.association, 'gestionnaire') and self.association.gestionnaire == user:
            return True

        if not self.est_valide and self.membre == user:
            return True

        return False

    def peut_etre_valide_par(self, user):

        if not user or not getattr(user, "is_authenticated", False):
            return False

        if user.is_super_admin:
            return True

        if self.association.created_by == user:
            return True

        if hasattr(self.association, 'gestionnaire') and self.association.gestionnaire == user:
            return True

        return False

    def get_montant_cotisations(self):

        return sum(c.montant for c in self.cotisations.all())

    def get_montant_sanctions(self):

        return sum(s.montant_sanction for s in self.sanctions.all())

    def get_montant_epargnes(self):

        return sum(e.montant for e in self.epargnes.all())

    def get_montant_assurances(self):

        return sum(a.montant_paye for a in self.assurances.all())

    def verifier_coherence_montant(self):

        total_lie = (
                self.get_montant_cotisations() +
                self.get_montant_sanctions() +
                self.get_montant_epargnes() +
                self.get_montant_assurances()
        )
        return abs(self.montant - total_lie) < Decimal('0.01')  # Tolérance de 1 centime