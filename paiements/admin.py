from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse

from paiements.models import Paiement

@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display = [
        'reference',
        'membre_link',
        'association_link',
        'type_paiement',
        'montant_display',
        'mode_paiement',
        'date_paiement',
        'statut_badge',
        'coherence_badge',
    ]

    list_filter = [
        'type_paiement',
        'est_valide',
        'mode_paiement',
        'date_paiement',
        'association',
    ]

    search_fields = [
        'reference',
        'membre__username',
        'membre__email',
        'membre__first_name',
        'membre__last_name',
        'association__denomination',
    ]

    readonly_fields = [
        'reference',
        'created_at',
        'updated_at',
        'date_validation',
        'coherence_montant_display',
    ]

    fieldsets = (
        ('Informations principales', {
            'fields': (
                'reference',
                'membre',
                'association',
                'type_paiement',
            )
        }),
        ('Détails du paiement', {
            'fields': (
                'montant',
                'mode_paiement',
                'date_paiement',
                'lieu',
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
        ('Relations', {
            'fields': (
                'cotisations',
                'sanctions',
                'epargnes',
                'assurances',
            ),
            'classes': ('collapse',),
        }),
        ('Traçabilité', {
            'fields': (
                'enregistre_par',
                'created_at',
                'updated_at',
                'coherence_montant_display',
            ),
            'classes': ('collapse',),
        }),
    )

    filter_horizontal = ['cotisations', 'sanctions', 'epargnes', 'assurances']

    def membre_link(self, obj):
        url = reverse('admin:accounts_user_change', args=[obj.membre.id])
        return format_html('<a href="{}">{}</a>', url, obj.membre.get_full_name())

    membre_link.short_description = 'Membre'

    def association_link(self, obj):
        url = reverse('admin:associations_association_change', args=[obj.association.id])
        return format_html('<a href="{}">{}</a>', url, obj.association.denomination)

    association_link.short_description = 'Association'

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

    def coherence_badge(self, obj):
        coherent = obj.verifier_coherence_montant()
        if coherent:
            color = 'green'
            text = '✓'
        else:
            color = 'red'
            text = '✗'
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 50%; font-weight: bold;">{}</span>',
            color, text
        )

    coherence_badge.short_description = 'Cohérence'

    def coherence_montant_display(self, obj):
        coherent = obj.verifier_coherence_montant()
        if coherent:
            return format_html('<span style="color: green;">✓ Montant cohérent</span>')
        else:
            total_lie = (
                    obj.get_montant_cotisations() +
                    obj.get_montant_sanctions() +
                    obj.get_montant_epargnes() +
                    obj.get_montant_assurances()
            )
            return format_html(
                '<span style="color: red;">✗ Incohérence: {} FCFA (attendu) vs {} FCFA (total lié)</span>',
                obj.montant, total_lie
            )

    coherence_montant_display.short_description = 'Cohérence du montant'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('membre', 'association', 'valide_par', 'enregistre_par')

