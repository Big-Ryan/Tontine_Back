from rest_framework import permissions


class IsCotisationOwnerOrManager(permissions.BasePermission):

    def has_permission(self, request, view):

        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):

        user = request.user

        if user.is_super_admin:
            return True

        if request.method in permissions.SAFE_METHODS:
            if obj.membre == user:
                return True

        association = obj.tontine.association

        if association.created_by == user:
            return True

        if hasattr(association, 'gestionnaire') and association.gestionnaire == user:
            return True

        if obj.tontine.created_by == user:
            return True

        return False


class CanManageCotisations(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated


class CanViewCotisations(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.is_super_admin:
            return True

        if obj.membre == user:
            return True

        association = obj.tontine.association

        if association.created_by == user:
            return True

        if hasattr(association, 'gestionnaire') and association.gestionnaire == user:
            return True

        if obj.tontine.created_by == user:
            return True

        return False


class CanCreateCotisation(permissions.BasePermission):

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False

        if request.method == 'POST':
            tontine_id = request.data.get('tontine')
            membre_id = request.data.get('membre')

            if str(request.user.id) == str(membre_id):
                return True

            if tontine_id:
                from tontines.models import Tontine
                try:
                    tontine = Tontine.objects.get(id=tontine_id)

                    if request.user.is_super_admin:
                        return True

                    association = tontine.association
                    if association.created_by == request.user:
                        return True

                    if hasattr(association, 'gestionnaire') and association.gestionnaire == request.user:
                        return True

                    if tontine.created_by == request.user:
                        return True

                except Tontine.DoesNotExist:
                    return False

        return True


class CanUpdateCotisation(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.is_super_admin:
            return True

        return obj.peut_etre_modifiee_par(user)


class CanDeleteCotisation(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_super_admin

    def has_object_permission(self, request, view, obj):
        return request.user.is_super_admin


class CanVerifierPaiements(permissions.BasePermission):

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False

        if request.user.is_super_admin:
            return True

        if request.method == 'POST':
            tontine_id = request.data.get('tontine_id')

            if tontine_id:
                from tontines.models import Tontine
                try:
                    tontine = Tontine.objects.get(id=tontine_id)
                    return tontine.can_be_modified_by(request.user)
                except Tontine.DoesNotExist:
                    return False

        return False


class IsMemberOrManager(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.is_super_admin:
            return True

        if obj.membre == user:
            return True

        association = obj.tontine.association

        if association.created_by == user:
            return True

        if hasattr(association, 'gestionnaire') and association.gestionnaire == user:
            return True

        if obj.tontine.created_by == user:
            return True

        return False