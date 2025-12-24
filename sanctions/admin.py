from django.contrib import admin
from .models import Sanction


@admin.register(Sanction)
class SanctionAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'membre',
        'tontine',
        'type_sanction',
        'montant_sanction',
        'date_sanction',
        'est_payee',
        'attribuee_par',
    ]
    list_filter = [
        'type_sanction',
        'est_payee',
        'date_sanction',
    ]
    search_fields = [
        'membre__username',
        'membre__email',
        'tontine__denomination',
        'motif',
    ]
    readonly_fields = [
        'date_sanction',
        'date_paiement',
        'created_at',
        'updated_at',
    ]
    fieldsets = (
        ('Informations principales', {
            'fields': (
                'tontine',
                'membre',
                'type_sanction',
                'montant_sanction',
                'motif',
            )
        }),
        ('Statut de paiement', {
            'fields': (
                'est_payee',
                'date_paiement',
            )
        }),
        ('Informations système', {
            'fields': (
                'date_sanction',
                'attribuee_par',
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',),
        }),
    )
    date_hierarchy = 'date_sanction'
    ordering = ['-date_sanction']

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
