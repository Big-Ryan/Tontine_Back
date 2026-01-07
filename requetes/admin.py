from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import Requete


@admin.register(Requete)
class RequeteAdmin(admin.ModelAdmin):
    list_display = [
        'numero_requete',
        'membre_link',
        'association_link',
        'motif_court',
        'priorite_badge',
        'statut_badge',
        'date_requete',
        'a_reponse_badge',
        'delai_badge',
    ]

    list_filter = [
        'statut',
        'priorite',
        'date_requete',
        'association',
        'gestionnaire',
    ]

    search_fields = [
        'numero_requete',
        'motif',
        'description',
        'membre__username',
        'membre__email',
        'membre__first_name',
        'membre__last_name',
    ]

    readonly_fields = [
        'numero_requete',
        'date_requete',
        'date_reponse',
        'date_cloture',
        'delai_reponse',
        'created_at',
        'updated_at',
    ]

    fieldsets = (
        ('Informations principales', {
            'fields': (
                'numero_requete',
                'membre',
                'association',
                'gestionnaire',
            )
        }),
        ('Détails de la requête', {
            'fields': (
                'date_requete',
                'motif',
                'description',
                'solution_souhaitee',
                'priorite',
                'piece_jointe',
            )
        }),
        ('Réponse', {
            'fields': (
                'reponse',
                'date_reponse',
                'repondu_par',
            )
        }),
        ('Statut et clôture', {
            'fields': (
                'statut',
                'date_cloture',
                'cloture_par',
            )
        }),
        ('Traçabilité', {
            'fields': (
                'delai_reponse',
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

    def motif_court(self, obj):
        return obj.motif[:50] + '...' if len(obj.motif) > 50 else obj.motif

    motif_court.short_description = 'Motif'

    def priorite_badge(self, obj):
        colors = {
            'BASSE': '#6c757d',
            'NORMALE': '#17a2b8',
            'HAUTE': '#ffc107',
            'URGENTE': '#dc3545',
        }
        color = colors.get(obj.priorite, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px; font-weight: bold;">{}</span>',
            color, obj.get_priorite_display()
        )

    priorite_badge.short_description = 'Priorité'

    def statut_badge(self, obj):
        colors = {
            'EN_ATTENTE': 'orange',
            'EN_COURS': 'blue',
            'RESOLU': 'green',
            'REJETE': 'red',
            'CLOTURE': 'gray',
        }
        color = colors.get(obj.statut, 'gray')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; border-radius: 3px;">{}</span>',
            color, obj.get_statut_display()
        )

    statut_badge.short_description = 'Statut'

    def a_reponse_badge(self, obj):
        if obj.a_reponse:
            return format_html('<span style="color: green;">✓</span>')
        return format_html('<span style="color: red;">✗</span>')

    a_reponse_badge.short_description = 'Réponse'

    def delai_badge(self, obj):
        delai = obj.delai_reponse
        if delai is None:
            return '-'

        if delai <= 1:
            color = 'green'
        elif delai <= 3:
            color = 'orange'
        else:
            color = 'red'

        return format_html(
            '<span style="color: {}; font-weight: bold;">{} j</span>',
            color, delai
        )

    delai_badge.short_description = 'Délai'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            'membre',
            'association',
            'gestionnaire',
            'repondu_par',
            'cloture_par'
        )