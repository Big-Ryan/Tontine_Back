from rest_framework import permissions


class CanViewSanction(permissions.BasePermission):

    message = "Vous ne pouvez voir que vos propres sanctions ou celles de vos tontines."

    def has_object_permission(self, request, view, obj):
        return obj.can_be_viewed_by(request.user)


class CanModifySanction(permissions.BasePermission):

    message = "Vous ne pouvez gérer que les sanctions de vos propres tontines."

    def has_permission(self, request, view):

        if request.method == 'POST':
            return request.user and request.user.is_authenticated and request.user.is_admin
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        return obj.can_be_modified_by(request.user)