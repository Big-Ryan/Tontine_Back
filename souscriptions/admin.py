from django.contrib import admin
from django.utils.html import format_html
from .models import Souscription


@admin.register(Souscription)
class SouscriptionAdmin(admin.ModelAdmin):

    list_display = [
        'membre_display',
        'tontine',
        'nom_souscription',
        'nombre_parts',
        'est_actif_display',
        'date_souscription',
    ]

    list_filter = [
        'est_actif',
        'date_souscription',
        'tontine__association',
        'tontine',
    ]

    search_fields = [
        'membre__username',
        'membre__email',
        'membre__first_name',
        'membre__last_name',
        'tontine__denomination',
        'nom_souscription',
    ]

    readonly_fields = [
        'date_souscription',
        'created_at',
        'updated_at',
        'association',
        'total_cotisation_par_periode'
    ]

    ordering = ['-date_souscription']

    fieldsets = (
        ('Souscription', {
            'fields': ('membre', 'tontine', 'association')
        }),
        ('Détails', {
            'fields': ('nom_souscription', 'nombre_parts', 'total_cotisation_par_periode')
        }),
        ('Statut', {
            'fields': ('est_actif', 'date_souscription')
        }),
        ('Traçabilité', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def membre_display(self, obj):

        return f"{obj.membre.get_full_name()} ({obj.membre.email})"

    membre_display.short_description = "Membre"

    def est_actif_display(self, obj):

        if obj.est_actif:
            return format_html(
                '<span style="color: green; font-weight: bold;">✓ Actif</span>'
            )
        return format_html(
            '<span style="color: red; font-weight: bold;">✗ Inactif</span>'
        )

    est_actif_display.short_description = "Statut"

    def get_queryset(self, request):

        qs = super().get_queryset(request)
        if request.user.is_super_admin:
            return qs
        if request.user.is_admin:
            return qs.filter(tontine__association__created_by=request.user)
        if request.user.is_member:
            return qs.filter(membre=request.user)
        return qs.none()
