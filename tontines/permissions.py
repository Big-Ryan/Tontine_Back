from rest_framework import permissions


class IsAssociationCreatorOrReadOnly(permissions.BasePermission):

    message = "Seul le créateur, le gestionnaire de l'association ou le Super Administrateur peut gérer ses tontines."

    def has_permission(self, request, view):

        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated

        return request.user and request.user.is_authenticated and request.user.is_admin

    def has_object_permission(self, request, view, obj):

        if request.method in permissions.SAFE_METHODS:
            return True

        return obj.can_be_modified_by(request.user)


class CanCreateTontineInAssociation(permissions.BasePermission):

    message = "Vous ne pouvez créer des tontines que pour les associations que vous créez ou gérez."

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated and request.user.is_admin):
            return False

        if request.method == 'POST':
            association_id = request.data.get('association')
            if not association_id:
                return False

            from associations.models import Association

            try:
                association = Association.objects.get(id=association_id)

                return (
                    association.created_by == request.user or
                    (hasattr(association, 'gestionnaire') and association.gestionnaire == request.user) or
                    request.user.is_super_admin
                )
            except Association.DoesNotExist:
                return False

        return True


class IsSuperAdminOrAssociationCreator(permissions.BasePermission):

    message = "Seul le créateur, le gestionnaire de l'association ou le Super Administrateur peut effectuer cette action."

    def has_object_permission(self, request, view, obj):

        if request.user.is_super_admin:
            return True

        if obj.association.created_by == request.user:
            return True

        if hasattr(obj.association, 'gestionnaire') and obj.association.gestionnaire == request.user:
            return True

        return False


class CanViewAllTontines(permissions.BasePermission):

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated