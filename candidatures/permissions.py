from rest_framework import permissions


class IsMemberOrReadOnly(permissions.BasePermission):

    message = "Seuls les membres peuvent candidater à une association."

    def has_permission(self, request, view):

        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated


        if request.method == 'POST':
            return request.user and request.user.is_authenticated and request.user.is_member

        return request.user and request.user.is_authenticated


class CanViewCandidature(permissions.BasePermission):

    message = "Vous ne pouvez voir que vos propres candidatures ou celles de vos associations."

    def has_object_permission(self, request, view, obj):
        return obj.can_be_viewed_by(request.user)


class CanProcessCandidature(permissions.BasePermission):

    message = "Seul l'admin de l'association peut traiter cette candidature."

    def has_object_permission(self, request, view, obj):
        return obj.can_be_processed_by(request.user)


class CanCancelCandidature(permissions.BasePermission):

    message = "Seul le membre peut annuler sa propre candidature."

    def has_object_permission(self, request, view, obj):
        return obj.can_be_cancelled_by(request.user)


class IsAssociationAdminOrMembre(permissions.BasePermission):


    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):

        if request.user == obj.membre:
            return True

        if request.user == obj.association.created_by or request.user.is_super_admin:
            return True

        return False