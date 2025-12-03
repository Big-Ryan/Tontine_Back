from rest_framework import permissions


class IsAdminUser(permissions.BasePermission):

    message = "Seuls les administrateurs peuvent créer des associations."

    def has_permission(self, request, view):
        return (
                request.user and
                request.user.is_authenticated and
                request.user.is_admin
        )


class IsCreatorOrReadOnly(permissions.BasePermission):

    message = "Vous ne pouvez modifier que les associations que vous avez créées."

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True

        if request.method == 'POST':
            return request.user and request.user.is_authenticated and request.user.is_admin

        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):

        if request.method in permissions.SAFE_METHODS:
            return True

        return obj.can_be_modified_by(request.user)


class IsSuperAdminOrCreator(permissions.BasePermission):

    message = "Seul le créateur ou le Super Administrateur peut effectuer cette action."

    def has_object_permission(self, request, view, obj):

        if request.user.is_super_admin:
            return True

        return obj.created_by == request.user


class CanViewAllAssociations(permissions.BasePermission):

    def has_permission(self, request, view):
        return True