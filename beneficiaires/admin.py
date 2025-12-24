from django.contrib import admin
from .models import Beneficiaire


@admin.register(Beneficiaire)
class BeneficiaireAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'membre',
        'tontine',
        'mois',
        'annee',
        'ordre',
        'montant_recu',
        'date_reception',
        'est_paye',
        'attribue_par',
    ]
    list_filter = [
        'est_paye',
        'mois',
        'annee',
        'date_reception',
    ]
    search_fields = [
        'membre__username',
        'membre__email',
        'tontine__denomination',
        'commentaire',
    ]
    readonly_fields = [
        'date_paiement_effectif',
        'created_at',
        'updated_at',
    ]
    fieldsets = (
        ('Informations principales', {
            'fields': (
                'tontine',
                'membre',
                'mois',
                'annee',
                'ordre',
            )
        }),
        ('Montants et dates', {
            'fields': (
                'montant_recu',
                'date_reception',
            )
        }),
        ('Statut de paiement', {
            'fields': (
                'est_paye',
                'date_paiement_effectif',
            )
        }),
        ('Informations complémentaires', {
            'fields': (
                'commentaire',
                'attribue_par',
            )
        }),
        ('Informations système', {
            'fields': (
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',),
        }),
    )
    date_hierarchy = 'date_reception'
    ordering = ['-annee', '-mois', 'ordre']

    def has_add_permission(self, request):

        return request.user.is_admin or request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        if obj:
            return obj.can_be_modified_by(request.user)
        return request.user.is_admin or request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        if obj:
            return obj.can_be_modified_by(request.user)
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        if obj:
            return obj.can_be_viewed_by(request.user)
        return request.user.is_authenticated
