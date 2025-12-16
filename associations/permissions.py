from rest_framework import permissions


class IsSuperAdminOnly(permissions.BasePermission):


    message = "Seuls les Super Administrateurs peuvent effectuer cette action."

    def has_permission(self, request, view):
        return (
                request.user and
                request.user.is_authenticated and
                request.user.is_super_admin
        )


class IsAdminUser(permissions.BasePermission):


    message = "Seuls les administrateurs peuvent effectuer cette action."

    def has_permission(self, request, view):
        return (
                request.user and
                request.user.is_authenticated and
                request.user.is_admin
        )


class IsCreatorOrReadOnly(permissions.BasePermission):


    message = "Vous n'avez pas les droits pour effectuer cette action."

    def has_permission(self, request, view):

        if request.method in permissions.SAFE_METHODS:
            return True

        if request.method == 'POST':
            return request.user and request.user.is_authenticated and request.user.is_super_admin

        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):

        if request.method in permissions.SAFE_METHODS:
            return True

        return obj.can_be_modified_by(request.user)


class IsSuperAdminOrCreator(permissions.BasePermission):


    message = "Seul le créateur, le gestionnaire ou un Super Administrateur peut effectuer cette action."

    def has_object_permission(self, request, view, obj):

        if request.user.is_super_admin:
            return True

        if hasattr(obj, 'gestionnaire') and obj.gestionnaire and request.user == obj.gestionnaire:
            return True

        # Créateur
        if hasattr(obj, 'created_by') and request.user == obj.created_by:
            return True

        return False


class CanManageMembers(permissions.BasePermission):


    message = "Vous n'avez pas les droits pour gérer les membres de cette association."

    def has_object_permission(self, request, view, obj):
        return obj.can_manage_members(request.user)


class CanViewAllAssociations(permissions.BasePermission):


    def has_permission(self, request, view):
        return True


class CanModifyAssociation(permissions.BasePermission):
    message = "Vous n'avez pas les droits pour modifier cette association."

    def has_object_permission(self, request, view, obj):
        return obj.can_be_modified_by(request.user)