from rest_framework import permissions


class RequetePermission(permissions.BasePermission):

    def has_permission(self, request, view):

        if not request.user or not request.user.is_authenticated:
            return False

        if view.action in ['list', 'create']:
            return True

        if view.action in ['statistiques']:
            return request.user.is_admin or request.user.is_super_admin

        return True

    def has_object_permission(self, request, view, obj):

        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_super_admin:
            return True

        if view.action == 'retrieve':
            return obj.peut_etre_consultee_par(request.user)

        if view.action in ['update', 'partial_update', 'destroy']:
            return obj.peut_etre_modifiee_par(request.user)

        if view.action in ['repondre', 'changer_statut', 'cloturer', 'rejeter']:
            return obj.peut_repondre(request.user)

        return False


class CanRespondToRequete(permissions.BasePermission):

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        return request.user.is_admin or request.user.is_super_admin

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        return obj.peut_repondre(request.user)

