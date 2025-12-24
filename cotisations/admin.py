from django.contrib import admin
from django.utils.html import format_html
from .models import Cotisation, CotisationManquante


@admin.register(Cotisation)
class CotisationAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'membre_display',
        'tontine_display',
        'periode_display',
        'montant',
        'statut_paiement',
        'date_cotisation',
        'created_at',
    ]

    list_filter = [
        'est_payee',
        'est_en_retard',
        'tontine__association',
        'tontine',
        'annee',
        'mois',
    ]

    search_fields = [
        'membre__first_name',
        'membre__last_name',
        'membre__email',
        'tontine__denomination',
        'souscription__nom_souscription',
    ]

    readonly_fields = [
        'created_at',
        'updated_at',
        'est_en_retard',
    ]

    fieldsets = (
        ('Informations générales', {
            'fields': (
                'tontine',
                'membre',
                'souscription',
            )
        }),
        ('Période', {
            'fields': (
                'mois',
                'annee',
                'numero_periode',
                'date_limite',
            )
        }),
        ('Paiement', {
            'fields': (
                'date_cotisation',
                'date_paiement_effectif',
                'montant',
                'est_payee',
                'est_en_retard',
            )
        }),
        ('Sanction', {
            'fields': (
                'sanction_appliquee',
            )
        }),
        ('Métadonnées', {
            'fields': (
                'enregistree_par',
                'commentaire',
                'created_at',
                'updated_at',
            )
        }),
    )

    def membre_display(self, obj):
        return obj.membre.get_full_name()

    membre_display.short_description = 'Membre'

    def tontine_display(self, obj):
        return f"{obj.tontine.denomination} ({obj.tontine.association.denomination})"

    tontine_display.short_description = 'Tontine'

    def periode_display(self, obj):
        return f"{obj.mois:02d}/{obj.annee} (P{obj.numero_periode})"

    periode_display.short_description = 'Période'

    def statut_paiement(self, obj):
        if not obj.est_payee:
            return format_html(
                '<span style="color: red; font-weight: bold;">Non payée</span>'
            )
        elif obj.est_en_retard:
            jours = obj.jours_de_retard()
            return format_html(
                '<span style="color: orange; font-weight: bold;">En retard ({} jours)</span>',
                jours
            )
        else:
            return format_html(
                '<span style="color: green; font-weight: bold;">En règle</span>'
            )

    statut_paiement.short_description = 'Statut'


@admin.register(CotisationManquante)
class CotisationManquanteAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'membre_display',
        'tontine_display',
        'periode_display',
        'montant_du',
        'statut_display',
        'date_limite_depassee',
        'created_at',
    ]

    list_filter = [
        'est_reglee',
        'tontine__association',
        'tontine',
        'annee',
        'mois',
    ]

    search_fields = [
        'membre__first_name',
        'membre__last_name',
        'tontine__denomination',
    ]

    readonly_fields = [
        'created_at',
        'updated_at',
    ]

    fieldsets = (
        ('Informations générales', {
            'fields': (
                'tontine',
                'membre',
                'souscription',
            )
        }),
        ('Période manquée', {
            'fields': (
                'mois',
                'annee',
                'numero_periode',
                'date_limite_depassee',
                'montant_du',
            )
        }),
        ('Sanction et règlement', {
            'fields': (
                'sanction_generee',
                'est_reglee',
                'date_reglement',
            )
        }),
        ('Métadonnées', {
            'fields': (
                'created_at',
                'updated_at',
            )
        }),
    )

    def membre_display(self, obj):
        return obj.membre.get_full_name()

    membre_display.short_description = 'Membre'

    def tontine_display(self, obj):
        return f"{obj.tontine.denomination}"

    tontine_display.short_description = 'Tontine'

    def periode_display(self, obj):
        return f"{obj.mois:02d}/{obj.annee} (P{obj.numero_periode})"

    periode_display.short_description = 'Période'

    def statut_display(self, obj):
        if obj.est_reglee:
            return format_html(
                '<span style="color: green; font-weight: bold;">Réglée le {}</span>',
                obj.date_reglement.strftime('%d/%m/%Y') if obj.date_reglement else '?'
            )
        else:
            return format_html(
                '<span style="color: red; font-weight: bold;">Non réglée</span>'
            )

    statut_display.short_description = 'Statut'