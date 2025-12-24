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

                is_creator = association.created_by == request.user
                is_gestionnaire = (
                    hasattr(association, 'gestionnaire') and 
                    association.gestionnaire == request.user
                )
                is_superadmin = request.user.is_super_admin

                return is_creator or is_gestionnaire or is_superadmin

            except Association.DoesNotExist:
                return False

        return True


class IsSuperAdminOrAssociationCreatorOrGestionnaire(permissions.BasePermission):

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


class CanManageTontineMembers(permissions.BasePermission):

    message = "Seul le créateur ou le gestionnaire de l'association peut gérer les membres de la tontine."

    def has_object_permission(self, request, view, obj):

        if request.user.is_super_admin:
            return True

        if obj.association.created_by == request.user:
            return True

        if hasattr(obj.association, 'gestionnaire') and obj.association.gestionnaire == request.user:
            return True

        return False