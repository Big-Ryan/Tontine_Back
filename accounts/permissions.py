from rest_framework import permissions


class IsSuperAdmin(permissions.BasePermission):

    message = "Vous devez être Super Administrateur pour effectuer cette action."

    def has_permission(self, request, view):
        return (
                request.user and
                request.user.is_authenticated and
                request.user.is_super_admin
        )

class IsAdmin(permissions.BasePermission):

    message = "Vous devez être administrateur pour effectuer cette action."

    def has_permission(self, request, view):
        return (
                request.user and
                request.user.is_authenticated and
                request.user.is_admin
        )


class IsMember(permissions.BasePermission):

    message = "Vous devez être membre pour effectuer cette action."

    def has_permission(self, request, view):
        return (
                request.user and
                request.user.is_authenticated and
                request.user.is_member
        )


class IsOwnerOrSuperAdmin(permissions.BasePermission):

    message = "Vous ne pouvez accéder qu'à vos propres données."

    def has_object_permission(self, request, view, obj):

        if request.user.is_super_admin:
            return True

        if hasattr(obj, 'id') and hasattr(request.user, 'id'):
            return obj.id == request.user.id

        if hasattr(obj, 'created_by'):
            return obj.created_by == request.user
        if hasattr(obj, 'owner'):
            return obj.owner == request.user

        return False


class IsOwnerOrAdmin(permissions.BasePermission):

    message = "Vous ne pouvez modifier que vos propres données."

    def has_object_permission(self, request, view, obj):

        if request.user.is_admin:

            if request.user.role == 'ADMIN':
                if hasattr(obj, 'id') and hasattr(request.user, 'id'):
                    return obj.id == request.user.id
                if hasattr(obj, 'created_by'):
                    return obj.created_by == request.user
                if hasattr(obj, 'owner'):
                    return obj.owner == request.user
                return False

            return True

        return obj == request.user


class IsAdminOrReadOnly(permissions.BasePermission):

    def has_permission(self, request, view):

        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated

        return request.user and request.user.is_authenticated and request.user.is_admin


class CanCreateAdmin(permissions.BasePermission):

    message = "Seul le Super Administrateur peut créer des administrateurs."

    def has_permission(self, request, view):

        if not (request.user and request.user.is_authenticated and request.user.is_super_admin):
            return False

        if request.method == 'POST':
            requested_role = request.data.get('role', '').upper()

            if requested_role == 'ADMIN':
                return request.user.is_super_admin

            return True

        return True


class CanViewAllUsers(permissions.BasePermission):

    message = "Seul le Super Administrateur peut consulter tous les utilisateurs."

    def has_permission(self, request, view):
        return (
                request.user and
                request.user.is_authenticated and
                request.user.is_super_admin
        )