from django.contrib import admin
from .models import Tontine


@admin.register(Tontine)
class TontineAdmin(admin.ModelAdmin):

    list_display = [
        'denomination',
        'association',
        'periodicite',
        'montant_cotisation',
        'date_debut',
        'date_fin',
        'est_active',
        'est_bloquee',
        'created_by',
        'created_at'
    ]

    list_filter = [
        'periodicite',
        'est_active',
        'est_bloquee',
        'date_debut',
        'date_fin',
        'association',
        'created_by'
    ]

    search_fields = [
        'denomination',
        'association__denomination',
        'created_by__username',
        'created_by__email'
    ]

    readonly_fields = ['created_at', 'updated_at', 'is_ongoing', 'is_finished', 'days_remaining']

    ordering = ['-created_at']

    fieldsets = (
        ('Association', {
            'fields': ('association',)
        }),
        ('Informations générales', {
            'fields': ('denomination', 'periodicite', 'montant_cotisation')
        }),
        ('Dates', {
            'fields': ('date_debut', 'date_fin', 'date_butoir')
        }),
        ('Sanctions (optionnelles)', {
            'fields': ('sanction_non_beneficiee', 'sanction_beneficiee'),
            'classes': ('collapse',)
        }),
        ('Statuts', {
            'fields': ('est_active', 'est_bloquee')
        }),
        ('Informations calculées', {
            'fields': ('is_ongoing', 'is_finished', 'days_remaining'),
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

    def get_queryset(self, request):

        qs = super().get_queryset(request)
        if request.user.is_super_admin:
            return qs
        if request.user.is_admin:
            return qs.filter(association__created_by=request.user)
        return qs.none()
