from django.contrib import admin
from .models import Association


@admin.register(Association)
class AssociationAdmin(admin.ModelAdmin):

    list_display = [
        'denomination',
        'statut',
        'frais_inscription',
        'plafond_assurance',
        'created_by',
        'date_creation',
        'created_at'
    ]
    list_filter = ['statut', 'date_creation', 'created_by']
    search_fields = ['denomination', 'compte_om', 'compte_momo', 'compte_bancaire']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']

    fieldsets = (
        ('Informations générales', {
            'fields': ('denomination', 'date_creation', 'statut')
        }),
        ('Informations financières', {
            'fields': ('frais_inscription', 'plafond_assurance')
        }),
        ('Comptes de paiement', {
            'fields': ('compte_om', 'compte_momo', 'compte_bancaire'),
            'classes': ('collapse',)
        }),
        ('Traçabilité', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):

        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
