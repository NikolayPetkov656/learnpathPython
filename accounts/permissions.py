def can_manage(user, obj, action="change"):
    if not user.is_authenticated:
        return False

    if obj.is_owned_by(user):
        return True

    options = obj._meta

    return user.has_perm(f"{options.app_label}.{action}_{options.model_name}")
