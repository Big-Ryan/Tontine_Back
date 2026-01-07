from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse

from assurances.models import Assurance

@admin.register(Assurance)
class AssuranceAdmin(admin.ModelAdmin):
    list_display = [
        'numero_police',
        'membre_link',
        'association_link',
        'type_assurance',
        'progression_display',
        'statut_badge',
        'date_souscription',
    ]

    list_filter = [
        'statut',
        'est_complet',
        'type_assurance',
        'date_souscription',
        'association',
    ]

    search_fields = [
        'numero_police',
        'membre__username',
        'membre__email',
        'membre__first_name',
        'membre__last_name',
        'association__denomination',
    ]

    readonly_fields = [
        'numero_police',
        'montant_restant_display',
        'pourcentage_paye_display',
        'est_active_display',
        'created_at',
        'updated_at',
        'date_validation',
    ]

    fieldsets = (
        ('Informations principales', {
            'fields': (
                'numero_police',
                'membre',
                'association',
                'type_assurance',
            )
        }),
        ('Montants', {
            'fields': (
                'montant_total',
                'montant_paye',
                'montant_restant_display',
                'pourcentage_paye_display',
            )
        }),
        ('Statut', {
            'fields': (
                'statut',
                'est_complet',
                'est_active_display',
            )
        }),
        ('Dates', {
            'fields': (
                'date_souscription',
                'date_expiration',
                'date_validation',
            )
        }),
        ('Informations complémentaires', {
            'fields': (
                'beneficiaires',
                'documents',
                'commentaire',
            ),
            'classes': ('collapse',),
        }),
        ('Traçabilité', {
            'fields': (
                'enregistre_par',
                'valide_par',
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',),
        }),
    )

    def membre_link(self, obj):
        url = reverse('admin:accounts_user_change', args=[obj.membre.id])
        return format_html('<a href="{}">{}</a>', url, obj.membre.get_full_name())

    membre_link.short_description = 'Membre'

    def association_link(self, obj):
        url = reverse('admin:associations_association_change', args=[obj.association.id])
        return format_html('<a href="{}">{}</a>', url, obj.association.denomination)

    association_link.short_description = 'Association'

    def progression_display(self, obj):
        pourcentage = obj.pourcentage_paye
        return format_html(
            '{:,.0f} / {:,.0f} FCFA ({}%)',
            obj.montant_paye,
            obj.montant_total,
            int(pourcentage)
        )

    progression_display.short_description = 'Progression'

    def statut_badge(self, obj):
        colors = {
            'EN_COURS': 'orange',
            'COMPLET': 'green',
            'SUSPENDU': 'gray',
            'ANNULE': 'red',
        }
        color = colors.get(obj.statut, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color, obj.get_statut_display()
        )

    statut_badge.short_description = 'Statut'

    def montant_restant_display(self, obj):
        return f"{obj.montant_restant:,.0f} FCFA"

    montant_restant_display.short_description = 'Montant restant'

    def pourcentage_paye_display(self, obj):
        pourcentage = obj.pourcentage_paye
        return f"{pourcentage:.2f}%"

    pourcentage_paye_display.short_description = 'Pourcentage payé'

    def est_active_display(self, obj):
        if obj.est_active:
            return format_html('<span style="color: green;">✓ Active</span>')
        else:
            return format_html('<span style="color: red;">✗ Inactive</span>')

    est_active_display.short_description = 'État'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('membre', 'association', 'valide_par', 'enregistre_par')
