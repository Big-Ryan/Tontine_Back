from rest_framework import permissions


class IsMemberWithAcceptedCandidature(permissions.BasePermission):

    message = "Seuls les membres avec une candidature acceptée peuvent souscrire à une tontine."

    def has_permission(self, request, view):

        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated


        if request.method == 'POST':
            return request.user and request.user.is_authenticated and request.user.is_member

        return request.user and request.user.is_authenticated


class CanViewSouscription(permissions.BasePermission):

    message = "Vous ne pouvez voir que vos propres souscriptions ou celles de vos associations."

    def has_object_permission(self, request, view, obj):
        return obj.can_be_viewed_by(request.user)


class CanModifySouscription(permissions.BasePermission):

    message = "Vous ne pouvez modifier que vos propres souscriptions."

    def has_object_permission(self, request, view, obj):
        return obj.can_be_modified_by(request.user)


class IsOwnerOrAssociationAdmin(permissions.BasePermission):


    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):

        if request.user == obj.membre:
            return True

        if request.method in permissions.SAFE_METHODS:
            if request.user == obj.tontine.association.created_by or request.user.is_super_admin:
                return True

        return False