from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal

User = get_user_model()


class CaisseEpargne(models.Model):

    TYPE_EPARGNE_CHOICES = [
        ('COLLECTIVE', 'Collective'),
        ('INDIVIDUELLE', 'Individuelle'),
        ('PROJET', 'Projet spécifique'),
        ('URGENCE', 'Fonds d\'urgence'),
    ]

    STATUT_CHOICES = [
        ('ACTIVE', 'Active'),
        ('FERMEE', 'Fermée'),
        ('SUSPENDUE', 'Suspendue'),
    ]

    nom = models.CharField(
        max_length=200,
        verbose_name="Nom de la caisse",
        help_text="Nom descriptif de la caisse d'épargne"
    )

    type_epargne = models.CharField(
        max_length=20,
        choices=TYPE_EPARGNE_CHOICES,
        verbose_name="Type d'épargne",
        help_text="Type de caisse d'épargne"
    )

    association = models.ForeignKey(
        'associations.Association',
        on_delete=models.CASCADE,
        related_name='caisses_epargne',
        verbose_name="Association",
        help_text="Association gérant cette caisse"
    )

    membre = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='caisses_epargne_personnelles',
        verbose_name="Membre",
        help_text="Membre propriétaire (pour les caisses individuelles)"
    )

    date_creation = models.DateField(
        default=timezone.now,
        verbose_name="Date de création",
        help_text="Date de création de la caisse"
    )

    date_cloture = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de clôture",
        help_text="Date de fermeture de la caisse"
    )

    montant_objectif = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name="Montant objectif (FCFA)",
        help_text="Objectif d'épargne (optionnel)"
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='ACTIVE',
        verbose_name="Statut",
        help_text="Statut actuel de la caisse"
    )

    description = models.TextField(
        blank=True,
        verbose_name="Description",
        help_text="Description et objectifs de la caisse"
    )

    creee_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='caisses_creees',
        verbose_name="Créée par",
        help_text="Personne ayant créé la caisse"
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
        verbose_name = "Caisse d'épargne"
        verbose_name_plural = "Caisses d'épargne"
        ordering = ['-date_creation']
        indexes = [
            models.Index(fields=['association', 'statut']),
            models.Index(fields=['membre', 'statut']),
            models.Index(fields=['type_epargne']),
        ]

    def __str__(self):
        return f"{self.nom} ({self.get_type_epargne_display()}) - {self.montant_total} FCFA"

    @property
    def montant_total(self):

        return self.epargnes.aggregate(
            total=models.Sum('montant')
        )['total'] or Decimal('0.00')

    @property
    def nombre_epargnes(self):

        return self.epargnes.count()

    @property
    def est_active(self):

        return self.statut == 'ACTIVE'

    @property
    def pourcentage_objectif(self):

        if self.montant_objectif and self.montant_objectif > 0:
            return (self.montant_total / self.montant_objectif) * 100
        return None

    def fermer(self, user=None):

        self.statut = 'FERMEE'
        self.date_cloture = timezone.now().date()
        self.save()

    def suspendre(self):

        self.statut = 'SUSPENDUE'
        self.save()

    def reactiver(self):

        self.statut = 'ACTIVE'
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

        if self.type_epargne == 'INDIVIDUELLE' and self.membre == user:
            return True

        return False


class Epargne(models.Model):

    TYPE_OPERATION_CHOICES = [
        ('DEPOT', 'Dépôt'),
        ('RETRAIT', 'Retrait'),
    ]

    caisse_epargne = models.ForeignKey(
        CaisseEpargne,
        on_delete=models.CASCADE,
        related_name='epargnes',
        verbose_name="Caisse d'épargne",
        help_text="Caisse contenant cette épargne"
    )

    membre = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='epargnes',
        verbose_name="Membre",
        help_text="Membre effectuant l'épargne"
    )

    type_operation = models.CharField(
        max_length=10,
        choices=TYPE_OPERATION_CHOICES,
        default='DEPOT',
        verbose_name="Type d'opération",
        help_text="Type d'opération (dépôt ou retrait)"
    )

    montant = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name="Montant (FCFA)",
        help_text="Montant de l'épargne"
    )

    date_epargne = models.DateField(
        default=timezone.now,
        verbose_name="Date de l'épargne",
        help_text="Date de l'opération d'épargne"
    )

    motif = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Motif",
        help_text="Motif de l'épargne ou du retrait"
    )

    reference = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Référence",
        help_text="Référence unique de l'opération"
    )

    commentaire = models.TextField(
        blank=True,
        verbose_name="Commentaire",
        help_text="Notes ou commentaires"
    )

    est_valide = models.BooleanField(
        default=False,
        verbose_name="Est validé",
        help_text="Indique si l'opération a été validée"
    )

    date_validation = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de validation"
    )

    valide_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='epargnes_validees',
        verbose_name="Validé par",
        help_text="Gestionnaire ayant validé l'opération"
    )

    enregistre_par = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='epargnes_enregistrees',
        verbose_name="Enregistré par"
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
        verbose_name = "Épargne"
        verbose_name_plural = "Épargnes"
        ordering = ['-date_epargne']
        indexes = [
            models.Index(fields=['caisse_epargne', 'membre']),
            models.Index(fields=['date_epargne']),
            models.Index(fields=['type_operation']),
            models.Index(fields=['est_valide']),
            models.Index(fields=['reference']),
        ]

    def __str__(self):
        operation = "Dépôt" if self.type_operation == 'DEPOT' else "Retrait"
        return f"{operation} {self.reference} - {self.membre.get_full_name()} - {self.montant} FCFA"

    def save(self, *args, **kwargs):

        if not self.reference:
            from django.utils.crypto import get_random_string
            timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
            random_str = get_random_string(6, allowed_chars='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')
            prefix = 'DEP' if self.type_operation == 'DEPOT' else 'RET'
            self.reference = f"{prefix}-{timestamp}-{random_str}"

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

        association = self.caisse_epargne.association
        if association.created_by == user:
            return True

        if hasattr(association, 'gestionnaire') and association.gestionnaire == user:
            return True

        if not self.est_valide and self.membre == user:
            return True

        return False

    def peut_etre_consulte_par(self, user):

        if self.peut_etre_modifie_par(user):
            return True

        if self.membre == user:
            return True

        if self.caisse_epargne.type_epargne == 'COLLECTIVE':
            return True

        return False