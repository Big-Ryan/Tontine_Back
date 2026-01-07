from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse

from epargnes.models import CaisseEpargne, Epargne

@admin.register(CaisseEpargne)
class CaisseEpargneAdmin(admin.ModelAdmin):
    list_display = [
        'nom',
        'type_epargne',
        'association_link',
        'membre_link',
        'montant_total_display',
        'nombre_epargnes_display',
        'statut_badge',
        'date_creation',
    ]

    list_filter = [
        'type_epargne',
        'statut',
        'date_creation',
        'association',
    ]

    search_fields = [
        'nom',
        'description',
        'association__denomination',
        'membre__username',
        'membre__email',
    ]

    readonly_fields = [
        'montant_total_display',
        'nombre_epargnes_display',
        'pourcentage_objectif_display',
        'est_active_display',
        'created_at',
        'updated_at',
    ]

    fieldsets = (
        ('Informations principales', {
            'fields': (
                'nom',
                'type_epargne',
                'association',
                'membre',
            )
        }),
        ('Objectifs et montants', {
            'fields': (
                'montant_objectif',
                'montant_total_display',
                'pourcentage_objectif_display',
                'nombre_epargnes_display',
            )
        }),
        ('Statut', {
            'fields': (
                'statut',
                'est_active_display',
                'date_creation',
                'date_cloture',
            )
        }),
        ('Informations complémentaires', {
            'fields': (
                'description',
            ),
            'classes': ('collapse',),
        }),
        ('Traçabilité', {
            'fields': (
                'creee_par',
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',),
        }),
    )

    def association_link(self, obj):
        url = reverse('admin:associations_association_change', args=[obj.association.id])
        return format_html('<a href="{}">{}</a>', url, obj.association.denomination)

    association_link.short_description = 'Association'

    def membre_link(self, obj):
        if obj.membre:
            url = reverse('admin:accounts_user_change', args=[obj.membre.id])
            return format_html('<a href="{}">{}</a>', url, obj.membre.get_full_name())
        return '-'

    membre_link.short_description = 'Membre'

    def montant_total_display(self, obj):
        return f"{obj.montant_total:,.0f} FCFA"

    montant_total_display.short_description = 'Montant total'

    def nombre_epargnes_display(self, obj):
        return obj.nombre_epargnes

    nombre_epargnes_display.short_description = 'Nb. épargnes'

    def pourcentage_objectif_display(self, obj):
        if obj.pourcentage_objectif:
            return f"{obj.pourcentage_objectif:.2f}%"
        return '-'

    pourcentage_objectif_display.short_description = '% Objectif'

    def statut_badge(self, obj):
        colors = {
            'ACTIVE': 'green',
            'FERMEE': 'red',
            'SUSPENDUE': 'orange',
        }
        color = colors.get(obj.statut, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color, obj.get_statut_display()
        )

    statut_badge.short_description = 'Statut'

    def est_active_display(self, obj):
        if obj.est_active:
            return format_html('<span style="color: green;">✓ Active</span>')
        else:
            return format_html('<span style="color: red;">✗ Inactive</span>')

    est_active_display.short_description = 'État'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('association', 'membre', 'creee_par')

@admin.register(Epargne)
class EpargneAdmin(admin.ModelAdmin):
    list_display = [
        'reference',
        'caisse_link',
        'membre_link',
        'type_operation_badge',
        'montant_display',
        'date_epargne',
        'statut_badge',
    ]

    list_filter = [
        'type_operation',
        'est_valide',
        'date_epargne',
        'caisse_epargne__type_epargne',
        'caisse_epargne__association',
    ]

    search_fields = [
        'reference',
        'membre__username',
        'membre__email',
        'caisse_epargne__nom',
        'motif',
    ]

    readonly_fields = [
        'reference',
        'created_at',
        'updated_at',
        'date_validation',
    ]

    fieldsets = (
        ('Informations principales', {
            'fields': (
                'reference',
                'caisse_epargne',
                'membre',
                'type_operation',
            )
        }),
        ('Détails de l\'opération', {
            'fields': (
                'montant',
                'date_epargne',
                'motif',
                'commentaire',
            )
        }),
        ('Validation', {
            'fields': (
                'est_valide',
                'date_validation',
                'valide_par',
            )
        }),
        ('Traçabilité', {
            'fields': (
                'enregistre_par',
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',),
        }),
    )

    def caisse_link(self, obj):
        url = reverse('admin:epargnes_caisseepargne_change', args=[obj.caisse_epargne.id])
        return format_html('<a href="{}">{}</a>', url, obj.caisse_epargne.nom)

    caisse_link.short_description = 'Caisse'

    def membre_link(self, obj):
        url = reverse('admin:accounts_user_change', args=[obj.membre.id])
        return format_html('<a href="{}">{}</a>', url, obj.membre.get_full_name())

    membre_link.short_description = 'Membre'

    def type_operation_badge(self, obj):
        if obj.type_operation == 'DEPOT':
            color = 'green'
            text = '↑ Dépôt'
        else:
            color = 'orange'
            text = '↓ Retrait'
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color, text
        )

    type_operation_badge.short_description = 'Type'

    def montant_display(self, obj):
        return f"{obj.montant:,.0f} FCFA"

    montant_display.short_description = 'Montant'

    def statut_badge(self, obj):
        if obj.est_valide:
            color = 'green'
            text = 'Validé'
        else:
            color = 'orange'
            text = 'En attente'
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color, text
        )

    statut_badge.short_description = 'Statut'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('caisse_epargne', 'membre', 'valide_par', 'enregistre_par')