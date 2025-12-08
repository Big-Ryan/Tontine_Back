from django.contrib import admin
from django.utils.html import format_html
from .models import Candidature


@admin.register(Candidature)
class CandidatureAdmin(admin.ModelAdmin):

    list_display = [
        'membre_display',
        'association',
        'date_candidature',
        'statut_display',
        'frais_payes',
        'mode_paiement',
        'date_traitement',
        'traite_par'
    ]

    list_filter = [
        'statut',
        'mode_paiement',
        'date_candidature',
        'date_traitement',
        'association'
    ]

    search_fields = [
        'membre__username',
        'membre__email',
        'membre__first_name',
        'membre__last_name',
        'association__denomination'
    ]

    readonly_fields = [
        'date_candidature',
        'created_at',
        'updated_at',
        'date_traitement',
        'is_en_attente',
        'is_acceptee',
        'is_refusee',
        'is_annulee'
    ]

    ordering = ['-date_candidature']

    fieldsets = (
        ('Candidature', {
            'fields': ('membre', 'association', 'date_candidature')
        }),
        ('Paiement', {
            'fields': ('frais_payes', 'mode_paiement')
        }),
        ('Statut', {
            'fields': ('statut', 'date_traitement', 'traite_par')
        }),
        ('Commentaires', {
            'fields': ('commentaire_membre', 'commentaire_admin'),
            'classes': ('collapse',)
        }),
        ('Informations calculées', {
            'fields': ('is_en_attente', 'is_acceptee', 'is_refusee', 'is_annulee'),
            'classes': ('collapse',)
        }),
        ('Traçabilité', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def membre_display(self, obj):

        return f"{obj.membre.get_full_name()} ({obj.membre.email})"

    membre_display.short_description = "Membre"

    def statut_display(self, obj):

        colors = {
            'EN_ATTENTE': 'orange',
            'ACCEPTEE': 'green',
            'REFUSEE': 'red',
            'ANNULEE': 'gray'
        }
        color = colors.get(obj.statut, 'black')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_statut_display()
        )

    statut_display.short_description = "Statut"

    def get_queryset(self, request):

        qs = super().get_queryset(request)
        if request.user.is_super_admin:
            return qs
        if request.user.is_admin:
            return qs.filter(association__created_by=request.user)
        if request.user.is_member:
            return qs.filter(membre=request.user)
        return qs.none()

    def has_change_permission(self, request, obj=None):

        if obj is None:
            return True
        if request.user.is_super_admin:
            return True
        if request.user.is_admin and obj.association.created_by == request.user:
            return True
        return False
