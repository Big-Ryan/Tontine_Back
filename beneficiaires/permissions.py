from rest_framework import permissions


class CanViewBeneficiaire(permissions.BasePermission):

    message = "Vous ne pouvez voir que les bénéficiaires de vos propres tontines."

    def has_object_permission(self, request, view, obj):
        return obj.can_be_viewed_by(request.user)


class CanModifyBeneficiaire(permissions.BasePermission):

    message = "Seul le gestionnaire ou créateur de l'association peut modifier les bénéficiaires."

    def has_permission(self, request, view):

        return request.user and request.user.is_authenticated and request.user.is_admin

    def has_object_permission(self, request, view, obj):
        return obj.can_be_modified_by(request.user)


class CanCreateBeneficiaire(permissions.BasePermission):

    message = "Vous ne pouvez créer des bénéficiaires que pour vos propres tontines."

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated and request.user.is_admin):
            return False

        if request.method == 'POST':
            tontine_id = request.data.get('tontine')
            if not tontine_id:
                return False

            from tontines.models import Tontine

            try:
                tontine = Tontine.objects.get(id=tontine_id)

                return (
                        tontine.association.created_by == request.user or
                        (hasattr(tontine.association,
                                 'gestionnaire') and tontine.association.gestionnaire == request.user) or
                        request.user.is_super_admin
                )
            except Tontine.DoesNotExist:
                return False

        return True