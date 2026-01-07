from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal

User = get_user_model()


class Assurance(models.Model):

    STATUT_CHOICES = [
        ('EN_COURS', 'En cours'),
        ('COMPLET', 'Complet'),
        ('SUSPENDU', 'Suspendu'),
        ('ANNULE', 'Annulé'),
    ]

    membre = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='assurances',
        verbose_name="Membre",
        help_text="Membre assuré"
    )

    association = models.ForeignKey(
        'associations.Association',
        on_delete=models.CASCADE,
        related_name='assurances',
        verbose_name="Association",
        help_text="Association gérant l'assurance"
    )

    montant_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name="Montant total (FCFA)",
        help_text="Montant total de l'assurance à payer"
    )

    montant_paye = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name="Montant payé (FCFA)",
        help_text="Montant déjà payé"
    )

    date_souscription = models.DateField(
        default=timezone.now,
        verbose_name="Date de souscription",
        help_text="Date de début de l'assurance"
    )

    date_validation = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de validation",
        help_text="Date à laquelle l'assurance a été complètement payée et validée"
    )

    date_expiration = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date d'expiration",
        help_text="Date de fin de couverture de l'assurance"
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='EN_COURS',
        verbose_name="Statut",
        help_text="Statut actuel de l'assurance"
    )

    est_complet = models.BooleanField(
        default=False,
        verbose_name="Est complet",
        help_text="Indique si le montant total a été payé"
    )

    numero_police = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Numéro de police",
        help_text="Numéro unique de la police d'assurance"
    )

    type_assurance = models.CharField(
        max_length=100,
        default="Assurance décès",
        verbose_name="Type d'assurance",
        help_text="Type de couverture (décès, maladie, etc.)"
    )

    beneficiaires = models.TextField(
        blank=True,
        verbose_name="Bénéficiaires",
        help_text="Liste des bénéficiaires en cas de sinistre"
    )

    documents = models.FileField(
        upload_to='assurances/documents/%Y/%m/',
        null=True,
        blank=True,
        verbose_name="Documents",
        help_text="Documents de l'assurance (contrat, etc.)"
    )

    commentaire = models.TextField(
        blank=True,
        verbose_name="Commentaire",
        help_text="Notes ou commentaires sur l'assurance"
    )

    enregistre_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assurances_enregistrees',
        verbose_name="Enregistré par",
        help_text="Personne ayant enregistré l'assurance"
    )

    valide_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assurances_validees',
        verbose_name="Validé par",
        help_text="Gestionnaire ayant validé l'assurance complète"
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
        verbose_name = "Assurance"
        verbose_name_plural = "Assurances"
        ordering = ['-date_souscription']
        indexes = [
            models.Index(fields=['membre', 'association']),
            models.Index(fields=['statut']),
            models.Index(fields=['est_complet']),
            models.Index(fields=['date_souscription']),
            models.Index(fields=['numero_police']),
        ]

    def __str__(self):
        return f"Assurance {self.numero_police} - {self.membre.get_full_name()} - {self.montant_paye}/{self.montant_total} FCFA"

    def save(self, *args, **kwargs):

        if not self.numero_police:
            from django.utils.crypto import get_random_string
            timestamp = timezone.now().strftime('%Y%m%d')
            random_str = get_random_string(8, allowed_chars='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')
            self.numero_police = f"ASS-{timestamp}-{random_str}"

        if self.montant_paye >= self.montant_total:
            self.est_complet = True
            if self.statut == 'EN_COURS':
                self.statut = 'COMPLET'
            if not self.date_validation:
                self.date_validation = timezone.now()
        else:
            self.est_complet = False

        super().save(*args, **kwargs)

    @property
    def montant_restant(self):

        return max(Decimal('0.00'), self.montant_total - self.montant_paye)

    @property
    def pourcentage_paye(self):

        if self.montant_total > 0:
            return (self.montant_paye / self.montant_total) * 100
        return Decimal('0.00')

    @property
    def est_active(self):

        if self.statut in ['SUSPENDU', 'ANNULE']:
            return False
        if self.date_expiration and self.date_expiration < timezone.now().date():
            return False
        return True

    def ajouter_paiement(self, montant, user=None):

        if montant <= 0:
            raise ValueError("Le montant doit être positif")

        self.montant_paye += Decimal(str(montant))

        if self.montant_paye >= self.montant_total:
            self.est_complet = True
            self.statut = 'COMPLET'
            if not self.date_validation:
                self.date_validation = timezone.now()
                self.valide_par = user

        self.save()

    def suspendre(self):

        self.statut = 'SUSPENDU'
        self.save()

    def reactiver(self):

        if self.est_complet:
            self.statut = 'COMPLET'
        else:
            self.statut = 'EN_COURS'
        self.save()

    def annuler(self):

        self.statut = 'ANNULE'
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

        return False

    def peut_etre_consulte_par(self, user):

        if self.peut_etre_modifie_par(user):
            return True

        if self.membre == user:
            return True

        return False