from rest_framework import permissions


class PaiementPermission(permissions.BasePermission):

    def has_permission(self, request, view):

        if not request.user or not request.user.is_authenticated:
            return False

        if view.action in ['list', 'create']:
            return True

        if view.action in ['statistiques']:
            return request.user.is_authenticated

        return True

    def has_object_permission(self, request, view, obj):

        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_super_admin:
            return True

        if view.action in ['retrieve']:
            if obj.membre == request.user:
                return True

            if obj.association.created_by == request.user:
                return True
            if hasattr(obj.association, 'gestionnaire') and obj.association.gestionnaire == request.user:
                return True
            return False

        if view.action in ['update', 'partial_update', 'destroy']:
            return obj.peut_etre_modifie_par(request.user)

        if view.action == 'valider':
            return obj.peut_etre_valide_par(request.user)

        return False


class CanValidatePaiement(permissions.BasePermission):

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        return request.user.is_admin or request.user.is_super_admin

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        return obj.peut_etre_valide_par(request.user)


class IsSuperAdmin(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_super_admin


class IsAdminOrSuperAdmin(permissions.BasePermission):

    def has_permission(self, request, view):
        return (request.user and
                request.user.is_authenticated and
                (request.user.is_admin or request.user.is_super_admin))


class IsMemberOrAbove(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated


class IsOwnerOrAdmin(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_super_admin:
            return True

        if hasattr(obj, 'membre'):
            return obj.membre == request.user

        if hasattr(obj, 'created_by'):
            return obj.created_by == request.user

        return False


class ReadOnly(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.method in permissions.SAFE_METHODS


class IsAssociationMember(permissions.BasePermission):

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_super_admin:
            return True

        if hasattr(obj, 'association'):
            association = obj.association
            return (association.membres.filter(id=request.user.id).exists() or
                    association.created_by == request.user or
                    (hasattr(association, 'gestionnaire') and association.gestionnaire == request.user))

        return False
