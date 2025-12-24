import django_filters
from .models import Cotisation, CotisationManquante


class CotisationFilter(django_filters.FilterSet):

    tontine = django_filters.NumberFilter(field_name='tontine__id')
    membre = django_filters.NumberFilter(field_name='membre__id')
    souscription = django_filters.NumberFilter(field_name='souscription__id')
    mois = django_filters.NumberFilter()
    annee = django_filters.NumberFilter()
    numero_periode = django_filters.NumberFilter()

    est_en_retard = django_filters.BooleanFilter()
    est_payee = django_filters.BooleanFilter()

    date_cotisation_debut = django_filters.DateFilter(
        field_name='date_cotisation',
        lookup_expr='gte'
    )
    date_cotisation_fin = django_filters.DateFilter(
        field_name='date_cotisation',
        lookup_expr='lte'
    )

    montant_min = django_filters.NumberFilter(
        field_name='montant',
        lookup_expr='gte'
    )
    montant_max = django_filters.NumberFilter(
        field_name='montant',
        lookup_expr='lte'
    )

    association = django_filters.NumberFilter(
        field_name='tontine__association__id'
    )

    class Meta:
        model = Cotisation
        fields = [
            'tontine',
            'membre',
            'souscription',
            'mois',
            'annee',
            'numero_periode',
            'est_en_retard',
            'est_payee',
        ]


class CotisationManquanteFilter(django_filters.FilterSet):

    tontine = django_filters.NumberFilter(field_name='tontine__id')
    membre = django_filters.NumberFilter(field_name='membre__id')
    souscription = django_filters.NumberFilter(field_name='souscription__id')
    mois = django_filters.NumberFilter()
    annee = django_filters.NumberFilter()

    est_reglee = django_filters.BooleanFilter()

    date_limite_debut = django_filters.DateFilter(
        field_name='date_limite_depassee',
        lookup_expr='gte'
    )
    date_limite_fin = django_filters.DateFilter(
        field_name='date_limite_depassee',
        lookup_expr='lte'
    )

    association = django_filters.NumberFilter(
        field_name='tontine__association__id'
    )

    class Meta:
        model = CotisationManquante
        fields = [
            'tontine',
            'membre',
            'souscription',
            'mois',
            'annee',
            'est_reglee',
        ]