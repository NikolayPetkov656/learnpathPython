from rest_framework import permissions


def can_manage(user, obj, action="change"):
    if not user.is_authenticated:
        return False

    if obj.is_owned_by(user):
        return True

    options = obj._meta

    return user.has_perm(f"{options.app_label}.{action}_{options.model_name}")


class CanManageOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True

        action = "delete" if request.method == "DELETE" else "change"

        return can_manage(request.user, obj, action)
